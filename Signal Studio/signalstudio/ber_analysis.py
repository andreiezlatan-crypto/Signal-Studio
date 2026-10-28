"""NRZ/AWGN eye-density estimates, not counted bit errors or RJ/DJ inference.

Reference: Ansys INTERCONNECT Eye Diagram, Gaussian BER estimation:
https://optics.ansys.com/hc/en-us/articles/360036107074

The two levels are classified by a separate, fixed voltage separator. Fitting
truncated, binned distributions can bias tails, especially for a closed eye.
No independent bit count, confidence interval or empirical BER is inferred.
"""
from __future__ import annotations
import numpy as np
from scipy.special import log_ndtr

SOURCE_URL='https://optics.ansys.com/hc/en-us/articles/360036107074-Eye-Diagram-EYE-INTERCONNECT-Element'
SCOPE=('NRZ / binary, independent Gaussian voltage noise; fixed level separator; '
       'estimated from unfiltered, binned eye populations. Not counted BER, '
       'not a validated RJ/DJ bathtub, not a compliance test. Population is not a bit count.')


def gaussian_log10_ber(mu0,sigma0,mu1,sigma1,threshold,p_one=.5):
    """Stable log10(P0*Pr(V0>=threshold)+P1*Pr(V1<threshold))."""
    values=np.asarray([mu0,sigma0,mu1,sigma1,p_one],dtype=float)
    if not np.isfinite(values).all() or sigma0<=0 or sigma1<=0 or mu1<=mu0 or not 0<p_one<1:
        raise ValueError('Model gaussian invalid: verifica nivelurile, sigma si probabilitatea bitului 1.')
    threshold=np.asarray(threshold,dtype=float)
    if not np.isfinite(threshold).all():raise ValueError('Prag invalid.')
    return np.logaddexp(np.log1p(-p_one)+log_ndtr((mu0-threshold)/sigma0),
                       np.log(p_one)+log_ndtr((threshold-mu1)/sigma1))/np.log(10.)


class EyeBERModel:
    """Read-only source histogram; only small slice profiles are allocated."""
    def __init__(self,hist,xe,ye):
        self.hist=np.asarray(hist);self.xe=np.asarray(xe,dtype=float);self.ye=np.asarray(ye,dtype=float)
        if self.hist.ndim!=2 or self.hist.shape!=(len(self.ye)-1,len(self.xe)-1):
            raise ValueError('Dimensiuni histograma BER invalide.')
        if (not np.isfinite(self.hist).all() or np.any(self.hist<0) or
            not np.isfinite(self.xe).all() or not np.isfinite(self.ye).all() or
            np.any(np.diff(self.xe)<=0) or np.any(np.diff(self.ye)<=0)):
            raise ValueError('BER necesita coordonate finite, ordonate si populatii nenegative.')
        self.x=(self.xe[:-1]+self.xe[1:])/2;self.y=(self.ye[:-1]+self.ye[1:])/2

    def fit(self,time_s,window_s,separator_v):
        if not np.isfinite([time_s,window_s,separator_v]).all() or window_s<0:
            raise ValueError('Fereastra BER invalida.')
        if not self.xe[0]<=time_s<=self.xe[-1]:raise ValueError('Momentul de esantionare este in afara datelor.')
        if not self.ye[0]<separator_v<self.ye[-1]:raise ValueError('Separatorul trebuie sa fie intre nivelurile logice.')
        left=np.searchsorted(self.x,time_s-window_s/2,side='left')
        right=np.searchsorted(self.x,time_s+window_s/2,side='right')
        if left==right:
            left=int(np.argmin(abs(self.x-time_s)));right=left+1
        profile=np.sum(self.hist[:,left:right],axis=1,dtype=float)
        result=dict(time_s=float(time_s),window_requested_s=float(window_s),
                    window_actual_s=[float(self.xe[left]),float(self.xe[right])],
                    separator_v=float(separator_v),slice_population=float(profile.sum()),
                    columns=int(right-left),warnings=[])
        for level,mask in ((0,self.y<separator_v),(1,self.y>=separator_v)):
            values=self.y[mask];weights=profile[mask];occupied=int(np.count_nonzero(weights));total=float(weights.sum())
            if occupied<3 or total<=0:
                raise ValueError('Dispersie nerezolvata: sunt necesare minimum 3 bin-uri ocupate pentru fiecare nivel. Nu se raporteaza BER=0.')
            mean=float(np.dot(values,weights)/total)
            variance=float(np.dot((values-mean)**2,weights)/total);sigma=float(np.sqrt(variance))
            if sigma<=0:raise ValueError('Sigma nula: date insuficiente pentru extrapolare BER.')
            result[f'mu{level}_v']=mean;result[f'sigma{level}_v']=sigma
            result[f'level{level}_population']=total
            skew=float(np.dot(((values-mean)/sigma)**3,weights)/total)
            kurt=float(np.dot(((values-mean)/sigma)**4,weights)/total-3)
            result[f'skew{level}']=skew;result[f'excess_kurtosis{level}']=kurt
            if abs(skew)>.8 or abs(kurt)>2:
                result['warnings'].append(f'Nivel {level}: distributie posibil negaussiana; extrapolarea poate fi eronata.')
            if occupied<5 or sigma<np.median(np.diff(self.ye)):
                result['warnings'].append(f'Nivel {level}: rezolutie verticala redusa fata de sigma.')
        result['q']=(result['mu1_v']-result['mu0_v'])/(result['sigma0_v']+result['sigma1_v'])
        if result['q']<3:result['warnings'].append('Separare mica intre niveluri; clasificarea prin separator poate subestima BER.')
        return result

    @staticmethod
    def evaluate(fit,threshold_v,p_one=.5):
        return gaussian_log10_ber(fit['mu0_v'],fit['sigma0_v'],fit['mu1_v'],fit['sigma1_v'],threshold_v,p_one)

    def surface(self,*,start_s,stop_s,window_s,separator_v,p_one=.5,phases=192,thresholds=160):
        """Log-BER map; unresolved phase slices stay NaN, never filled with zero."""
        if not self.xe[0]<=start_s<stop_s<=self.xe[-1]:raise ValueError('Interval temporal BER invalid.')
        if not 8<=phases<=512 or not 8<=thresholds<=512:raise ValueError('Rezolutie BER invalida.')
        times=np.linspace(start_s,stop_s,phases)
        voltage=np.linspace(self.ye[0],self.ye[-1],thresholds)
        logs=np.full((thresholds,phases),np.nan);fits=[]
        for i,time in enumerate(times):
            try:fit=self.fit(float(time),window_s,separator_v)
            except ValueError:fits.append(None);continue
            logs[:,i]=self.evaluate(fit,voltage,p_one);fits.append(fit)
        return dict(time_s=times,threshold_v=voltage,log10_ber=logs,fits=fits)
