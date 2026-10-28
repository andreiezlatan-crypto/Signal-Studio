"""Finite-population threshold-slice proxy. Not an empirical bit-error count.

Eye occupancy is dwell-time weighted, not a chronological crossing histogram.
Different edge slew rates and the selected voltage band bias this approximation.
Zero tail occupancy is unavailable, never an extrapolated BER=0.
"""
import numpy as np


def threshold_bathtub(hist,xe,ye,*,center_s,ui_s,threshold_v,band_rows=3,density=.5):
    h=np.asarray(hist);xe=np.asarray(xe);ye=np.asarray(ye)
    if h.shape!=(len(ye)-1,len(xe)-1) or not np.isfinite([center_s,ui_s,threshold_v,density]).all() or ui_s<=0 or not 0<density<=1:
        raise ValueError('Parametri bathtub observat invalizi.')
    if not xe[0]<center_s<xe[-1] or not ye[0]<threshold_v<ye[-1]:raise ValueError('Centrul sau pragul este in afara histogramei.')
    if not isinstance(band_rows,int) or not 1<=band_rows<=31:raise ValueError('Banda de prag trebuie sa aiba 1-31 randuri.')
    row=min(len(ye)-2,max(0,int(np.searchsorted(ye,threshold_v)-1)))
    low=max(0,row-band_rows//2);high=min(len(ye)-1,low+band_rows);low=max(0,high-band_rows)
    profile=np.sum(h[low:high],axis=0,dtype=float)
    if not np.isfinite(profile).all() or np.any(profile<0):raise ValueError('Populatii invalide la prag.')
    x=(xe[:-1]+xe[1:])/2;sides=[]
    for a,b in ((center_s-ui_s,center_s),(center_s,center_s+ui_s)):
        idx=np.flatnonzero((x>=a)&(x<b));w=profile[idx]
        if len(idx)<2 or np.count_nonzero(w)<3 or not w.sum()>0:
            raise ValueError('Populatie insuficienta pe una dintre marginile eye la prag. Verifica centrul, UI-ul si banda de tensiune.')
        mass=float(w.sum());edges=xe[np.r_[idx,idx[-1]+1]]
        cdf=np.clip(np.r_[0.,np.cumsum(w,dtype=float)/mass],0,1);cdf[-1]=1.
        survival=np.clip(np.r_[np.cumsum(w[::-1],dtype=float)[::-1]/mass,0.],0,1);survival[0]=1.
        mean=float(np.dot(x[idx],w)/mass);sigma=float(np.sqrt(np.dot((x[idx]-mean)**2,w)/mass))
        sides.append(dict(edges=edges,cdf=cdf,survival=survival,population=mass,mean_s=mean,sigma_s=sigma,
            minimum_positive_tail_mass=float(np.min(w[w>0])/mass),
            occupied_support_s=[float(edges[np.flatnonzero(w)[0]]),float(edges[np.flatnonzero(w)[-1]+1])]))
    times=np.unique(np.r_[sides[0]['edges'],sides[1]['edges']])
    left=np.interp(times,sides[0]['edges'],sides[0]['survival'],left=1,right=0)
    right=np.interp(times,sides[1]['edges'],sides[1]['cdf'],left=0,right=1)
    probability=np.clip(density*(left+right),0,1)
    logs=np.full(times.shape,np.nan);positive=probability>0;logs[positive]=np.log10(probability[positive])
    # The centre of an empty gap does not demonstrate zero errors.
    centre_p=float(density*(np.interp(center_s,sides[0]['edges'],sides[0]['survival'])+
                           np.interp(center_s,sides[1]['edges'],sides[1]['cdf'])))
    metadata=[]
    for side in sides:
        metadata.append({key:value for key,value in side.items() if key not in ('edges','cdf','survival')})
    return dict(time_s=times,log10_proxy=logs,center_log10_proxy=float(np.log10(centre_p)) if centre_p>0 else None,
        center_s=float(center_s),ui_s=float(ui_s),threshold_v=float(threshold_v),band_rows=int(high-low),
        voltage_band_v=[float(ye[low]),float(ye[high])],transition_density=float(density),sides=metadata,
        method='Native unfiltered eye threshold-band occupancy CDF; slew/dwell-weighted proxy, not TIE or counted BER',
        measured_ber=None,extrapolation=False,independent_bit_count=None)


def edge_limits(center,ui,sides):
    """Common zoom width for both edges; preserve absolute positions and scale."""
    centres=[side['mean_s'] for side in sides]
    width=max(max(side['occupied_support_s'][1]-side['occupied_support_s'][0] for side in sides)*1.4,ui*.015)
    width=min(width,ui*.9)
    return [(float(c-width/2),float(c+width/2)) for c in centres]


def automatic_reference(hist,xe,ye,*,hint_ui_s,hint_center_s):
    """Locate two rails and neighbouring transition groups, without editing data.

    Peak smoothing is used only for locating the initial window, never for CDFs.
    If the supplied UI is implausible, peak spacing is a geometric estimate,
    not a confirmed transmitter bit period.
    """
    from scipy.ndimage import gaussian_filter1d
    from scipy.signal import find_peaks
    h=np.asarray(hist);x=(xe[:-1]+xe[1:])/2;y=(ye[:-1]+ye[1:])/2
    weights=np.sum(h,axis=1,dtype=float);total=float(weights.sum())
    if not total>0:raise ValueError('Fisierul nu contine populatie pentru analiza BER.')
    cdf=np.cumsum(weights)/total
    means=np.interp([.25,.75],cdf,y)
    for _ in range(40):
        split=float(np.mean(means));new=[]
        for take in (y<split,y>=split):
            mass=float(weights[take].sum())
            if mass<=0:raise ValueError('Nu se disting doua niveluri logice in date.')
            new.append(float(np.dot(y[take],weights[take])/mass))
        if np.allclose(new,means,rtol=1e-8,atol=1e-15):break
        means=np.array(new)
    threshold=float(np.mean(new));row=int(np.clip(np.searchsorted(ye,threshold)-1,0,len(y)-1))
    low=max(0,row-2);high=min(len(y),row+3)
    profile=np.sum(h[low:high],axis=0,dtype=float)
    located=gaussian_filter1d(profile,sigma=2.)
    if not located.max()>0:raise ValueError('Nu exista populatie intre nivelurile logice.')
    peaks,_=find_peaks(located,distance=max(3,len(x)//9),prominence=float(located.max())*.035)
    if len(peaks)<2:raise ValueError('Nu se disting doua fronturi in exportul eye. Este necesara o fereastra eye mai larga.')
    span=float(xe[-1]-xe[0]);pairs=[]
    centre_hint=float(hint_center_s) if np.isfinite(hint_center_s) else float((xe[0]+xe[-1])/2)
    for i,a in enumerate(peaks[:-1]):
        for b in peaks[i+1:]:
            separation=float(x[b]-x[a])
            if separation<span*.14:continue
            centre=float((x[a]+x[b])/2)
            score=abs(centre-centre_hint)/span+.08*(1-float((located[a]+located[b])/(2*located.max())))
            pairs.append((score,centre,separation))
    if not pairs:raise ValueError('Fronturile detectate nu delimiteaza un ochi complet.')
    _,centre,separation=min(pairs)
    use_hint=np.isfinite(hint_ui_s) and hint_ui_s>0 and .75<separation/hint_ui_s<1.25
    ui=float(hint_ui_s if use_hint else separation)
    result=dict(center_s=centre,ui_s=ui,threshold_v=threshold,level_zero_v=float(new[0]),level_one_v=float(new[1]),
        ui_origin='configured UI consistent with edge spacing' if use_hint else 'geometric edge-spacing estimate; verify against transmitter bit rate',
        confirmed_ui=bool(use_hint),band_rows=5)
    # Fail explicitly rather than displaying an empty canvas.
    threshold_bathtub(h,xe,ye,center_s=centre,ui_s=ui,threshold_v=threshold,band_rows=5)
    return result
