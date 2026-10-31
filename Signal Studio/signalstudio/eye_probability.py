"""Model-dependent foreground/background posterior on eye populations.

Constrained Gaussian bands plus a uniform background, fitted by weighted EM.
This is a display hypothesis, not calibrated noise probability or measured BER.
No population is replaced by a fitted curve. Unknown columns are left intact.
"""
import numpy as np
from scipy.ndimage import gaussian_filter1d

NOISE_ACTIONS=('Estompeaza','Ascunde','Harta clasificarii','Original')


def fit_eye_probability(hist,band_percent=3.):
    h=np.asarray(hist,dtype=np.float32)
    if h.ndim!=2 or min(h.shape)<2 or not np.isfinite(h).all() or (h<0).any():raise ValueError('Populatie invalida pentru clasificare.')
    if not np.isfinite(band_percent) or not .5<=band_percent<=12:raise ValueError('Latime benzi model invalida.')
    rows,cols=h.shape;total=float(h.sum(dtype=float))
    posterior=np.full(h.shape,-1,dtype=np.float32)
    if total<=0:return posterior,dict(supported=False,reason='Populatie nula.',supported_columns=0)
    cdf=np.cumsum(h.sum(axis=1,dtype=float))/total
    lo,hi=np.searchsorted(cdf,[.002,.998]);lo=max(0,int(lo)-2);hi=min(rows-1,int(hi)+2)
    length=hi-lo+1
    if length<8:return posterior,dict(supported=False,reason='Domeniu de tensiune insuficient.',supported_columns=0)
    occupied=h.sum(axis=0)>0
    smooth=gaussian_filter1d(h[lo:hi+1],2.,axis=0,mode='nearest')
    median=np.median(smooth,axis=0);peak=np.percentile(smooth,99,axis=0)
    supported=occupied & (peak>np.maximum(median*1.4,1e-12))
    indices=np.flatnonzero(supported)
    if not len(indices):return posterior,dict(supported=False,reason='Nu se identifica benzi distincte de fundal.',supported_columns=0)
    group=max(1,int(np.ceil(length/256)));pad=(-length)%group
    fitting=np.pad(h[lo:hi+1,indices],((0,pad),(0,0))).reshape(-1,group,len(indices)).sum(axis=1).astype(float)
    starts=np.arange(len(fitting))*group
    y=(starts+np.minimum(starts+group,length))*.5/length
    probability=fitting/np.maximum(fitting.sum(axis=0),np.finfo(float).tiny)[None,:]
    k=4;mu=np.zeros((k,len(indices)))
    for j in range(len(indices)):mu[:,j]=np.interp(np.linspace(.12,.88,k),np.cumsum(probability[:,j]),y)
    band=max(band_percent/100,1.25/length);sigma=np.full_like(mu,band)
    pi=np.full_like(mu,.5/k);background=np.full(len(indices),.5)
    for _ in range(40):
        z=(y[:,None,None]-mu[None,:,:])/sigma[None,:,:]
        gaussian=np.exp(-.5*z*z)/(np.sqrt(2*np.pi)*sigma[None,:,:])*pi[None,:,:]
        denominator=gaussian.sum(axis=1)+background[None,:]+1e-15
        weights=gaussian/denominator[:,None,:]*probability[:,None,:]
        mass=weights.sum(axis=0)
        mu=(weights*y[:,None,None]).sum(axis=0)/np.maximum(mass,1e-12)
        sigma=np.sqrt((weights*(y[:,None,None]-mu[None,:,:])**2).sum(axis=0)/np.maximum(mass,1e-12))
        sigma=np.clip(sigma,max(.002,1/length),band);mu=np.clip(mu,0,1)
        background=np.clip((probability*background[None,:]/denominator).sum(axis=0),.08,.95)
        pi=mass/np.maximum(mass.sum(axis=0),1e-12)[None,:]*(1-background)[None,:]
    pi=np.where(pi>=.02,pi,0)
    alive=pi.sum(axis=0)>0
    indices=indices[alive];mu=mu[:,alive];sigma=sigma[:,alive];pi=pi[:,alive];background=background[alive]
    if not len(indices):return posterior,dict(supported=False,reason='Benzile nu au suport suficient.',supported_columns=0)
    yy=(np.arange(rows)-lo+.5)/length
    z=(yy[:,None,None]-mu[None,:,:])/sigma[None,:,:]
    signal=(np.exp(-.5*z*z)/(np.sqrt(2*np.pi)*sigma[None,:,:])*pi[None,:,:]).sum(axis=1)
    posterior[:,indices]=(signal/(signal+background[None,:]+1e-15)).astype(np.float32)
    posterior[:lo,indices]=0;posterior[hi+1:,indices]=0
    return posterior,dict(supported=True,supported_columns=len(indices),ambiguous_columns=int(np.count_nonzero(occupied)-len(indices)),
        model='4 constrained Gaussian bands + uniform background',calibrated=False,band_percent=float(band_percent),effective_band_percent=float(band*100),
        note='Posterior conditionat de model; nu probabilitate masurata de zgomot sau BER.')


def probability_gain(probability,*,threshold=.6,background_opacity=.02,action='Estompeaza'):
    if action not in NOISE_ACTIONS or not 0<threshold<1 or not 0<=background_opacity<=1:raise ValueError('Setari de clasificare invalide.')
    p=np.asarray(probability);unknown=p<0
    if action in ('Original','Harta clasificarii'):return np.ones(p.shape,dtype=np.float32)
    if action=='Ascunde':gain=(p>=threshold).astype(np.float32)
    else:
        weight=np.clip((p-threshold+.10)/.20,0,1)
        gain=background_opacity+(1-background_opacity)*weight
    return np.where(unknown,1.,gain).astype(np.float32)


def classified_rgba(rgba,probability,settings):
    rgba=np.array(rgba,dtype=np.float32,copy=True)
    action=settings['action']
    if action=='Harta clasificarii':
        from matplotlib import colormaps
        rgb=colormaps['RdYlGn'](np.clip(probability,0,1))[...,:3]
        rgba[...,:3]=np.where((probability<0)[...,None],.45,rgb)
    rgba[...,3]*=probability_gain(probability,threshold=settings['threshold'],background_opacity=settings['opacity'],action=action)
    return rgba
