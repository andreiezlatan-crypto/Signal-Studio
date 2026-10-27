"""Local linear/PCHIP evaluation without fitting or allocating a full spline.

PCHIP derivatives follow Fritsch--Butland weighted harmonic means and the
one-sided endpoint limiter (SciPy PchipInterpolator documentation). All original
samples remain unchanged. Interpolation is a model, not recovered information.
"""
import numpy as np

METHODS=('linear','pchip')


class WaveformInterpolator:
    def __init__(self,t,v,method='linear',max_gap=None):
        if method not in METHODS:raise ValueError('Metoda interpolare necunoscuta.')
        self.t=np.asarray(t);self.v=np.asarray(v);self.method=method;self.max_gap=max_gap
        self.band=None;self.candidates=None;self.edge_cache={}

    def prepare_band(self,low,high):
        """An exact index of potentially crossing segments, not decimation."""
        chunks=[]
        for start in range(0,len(self.t)-1,250000):
            end=min(len(self.t)-1,start+250000);a=self.v[start:end];b=self.v[start+1:end+1]
            take=(np.minimum(a,b)<=high)&(np.maximum(a,b)>=low)
            if self.max_gap is not None:take&=self.t[start+1:end+1]-self.t[start:end]<=self.max_gap
            chunks.append(np.flatnonzero(take)+start)
        self.candidates=np.concatenate(chunks);self.band=(low,high)

    @staticmethod
    def _endpoint(h0,h1,d0,d1):
        slope=((2*h0+h1)*d0-h0*d1)/(h0+h1)
        mismatch=np.sign(slope)!=np.sign(d0)
        limit=(np.sign(d0)!=np.sign(d1))&(np.abs(slope)>3*np.abs(d0))
        return np.where(mismatch,0.,np.where(limit,3*d0,slope))

    def _slopes(self,knots):
        t,v=self.t,self.v;n=len(t);k=np.asarray(knots);out=np.empty(k.shape)
        if n==2:return np.full(k.shape,(v[1]-v[0])/(t[1]-t[0]))
        inner=(k>0)&(k<n-1);idx=k[inner]
        ha=t[idx]-t[idx-1];hb=t[idx+1]-t[idx]
        a=(v[idx]-v[idx-1])/ha;b=(v[idx+1]-v[idx])/hb
        keep=(a!=0)&(b!=0)&(np.signbit(a)==np.signbit(b));m=np.zeros(len(idx))
        w1=2*hb+ha;w2=hb+2*ha
        m[keep]=(w1[keep]+w2[keep])/(w1[keep]/a[keep]+w2[keep]/b[keep])
        if self.max_gap is not None:
            m=np.where((ha>self.max_gap)&(hb<=self.max_gap),b,m)
            m=np.where((hb>self.max_gap)&(ha<=self.max_gap),a,m)
            m=np.where((ha>self.max_gap)&(hb>self.max_gap),0.,m)
        out[inner]=m
        left=k==0;right=k==n-1
        if np.any(left):
            h0=t[1]-t[0];h1=t[2]-t[1];d0=(v[1]-v[0])/h0;d1=(v[2]-v[1])/h1
            out[left]=d0 if self.max_gap is not None and h1>self.max_gap else self._endpoint(h0,h1,d0,d1)
        if np.any(right):
            h0=t[-1]-t[-2];h1=t[-2]-t[-3];d0=(v[-1]-v[-2])/h0;d1=(v[-2]-v[-3])/h1
            out[right]=d0 if self.max_gap is not None and h1>self.max_gap else self._endpoint(h0,h1,d0,d1)
        return out

    def _coefficients(self,idx):
        h=self.t[idx+1]-self.t[idx];delta=self.v[idx+1]-self.v[idx]
        m0=self._slopes(idx)*h;m1=self._slopes(idx+1)*h
        return -2*delta+m0+m1,3*delta-2*m0-m1,m0

    def evaluate(self,queries):
        q=np.asarray(queries,dtype=float);flat=q.ravel();t,v=self.t,self.v
        bounded=np.clip(np.where(np.isfinite(flat),flat,t[0]),t[0],t[-1])
        idx=np.clip(np.searchsorted(t,bounded,side='right')-1,0,len(t)-2)
        h=t[idx+1]-t[idx];s=(bounded-t[idx])/h
        valid=np.isfinite(flat)&(flat>=t[0])&(flat<=t[-1])
        if self.max_gap is not None:valid&=(h<=self.max_gap)|(flat==t[idx])|(flat==t[idx+1])
        if self.method=='linear':out=v[idx]+s*(v[idx+1]-v[idx])
        else:
            a,b,c=self._coefficients(idx);out=v[idx]+s*(c+s*(b+s*a))
        return np.where(valid,out,np.nan).reshape(q.shape)

    def crossings(self,level,edge='rising'):
        if edge not in ('rising','falling','both'):raise ValueError('Tip front necunoscut.')
        if not np.isfinite(level):raise ValueError('Prag nevalid.')
        key=(float(level),edge)
        if key in self.edge_cache:return self.edge_cache[key]
        t,v=self.t,self.v
        if self.band is not None and self.band[0]<=level<=self.band[1]:
            candidates=self.candidates
            a=v[candidates];b=v[candidates+1]
            rising=(a<level)&(b>=level);falling=(a>level)&(b<=level)
            idx=candidates[rising if edge=='rising' else falling if edge=='falling' else rising|falling]
        else:
            chunks=[]
            for start in range(0,len(t)-1,250000):
                end=min(len(t)-1,start+250000);a=v[start:end];b=v[start+1:end+1]
                rising=(a<level)&(b>=level);falling=(a>level)&(b<=level)
                take=rising if edge=='rising' else falling if edge=='falling' else rising|falling
                if self.max_gap is not None:take&=t[start+1:end+1]-t[start:end]<=self.max_gap
                chunks.append(np.flatnonzero(take)+start)
            idx=np.concatenate(chunks)
        h=t[idx+1]-t[idx];target=level-v[idx];delta=v[idx+1]-v[idx]
        if self.method=='linear':fraction=target/delta
        else:
            a,b,c=self._coefficients(idx);lo=np.zeros(len(idx));hi=np.ones(len(idx));rising=delta>0
            # Shape preservation makes each selected segment monotonic. A
            # bracketed solve cannot jump to a different edge or overshoot.
            for _ in range(36):
                s=(lo+hi)/2;before=((s*(c+s*(b+s*a)))<target)==rising
                lo=np.where(before,s,lo);hi=np.where(before,hi,s)
            fraction=(lo+hi)/2
        result=t[idx]+h*fraction;self.edge_cache[key]=result
        return result
