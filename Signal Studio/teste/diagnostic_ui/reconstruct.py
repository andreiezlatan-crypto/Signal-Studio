"""Rebuild measured/simulated eyes without altering source waveforms.

Run from the application folder: python -m teste.diagnostic_ui.reconstruct
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import numpy as np

from signalstudio.analysis_core import load_signal, external_clock_reference, fold_points


def rising_edges(source):
    t,v=source.t,source.v
    level=float(np.percentile(v,[10,90]).mean())
    k=np.flatnonzero((v[:-1]<level)&(v[1:]>=level))
    return t[k]+(level-v[k])/(v[k+1]-v[k])*(t[k+1]-t[k])


def clock_phase(times,edges):
    j=np.searchsorted(edges,times,side='right')-1
    keep=(j>=0)&(j<len(edges)-1)
    j=j[keep]
    return (times[keep]-edges[j])/(edges[j+1]-edges[j]),keep


def coherence(phases):
    return float(abs(np.mean(np.exp(2j*np.pi*phases))))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    base=Path('/Users/andrei/Desktop/Materiale Articol Conferinta/data')
    parser.add_argument('--measured',type=Path,default=base/'PCIe/tx/C1--Trace--00000.XMLper--00001.txt')
    parser.add_argument('--clock',type=Path,default=base/'PCIe/tx/C2--Trace--00000.XMLper--00001.txt')
    parser.add_argument('--simulated',type=Path,default=base/'DATE CSV SIMULARI/ANSYS/tx -corect.csv')
    parser.add_argument('--output',type=Path,default=Path.home()/'Desktop/Diagnostic_UI_Gen1_Gen3_2026-11-17')
    args=parser.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
    measured=load_signal(args.measured,kind='waveform')
    clock=load_signal(args.clock,kind='waveform')
    simulated=load_signal(args.simulated,kind='waveform',voltage_column='2')
    edges,info=external_clock_reference(clock,None,.1)
    measured_edges=rising_edges(measured);simulated_edges=rising_edges(simulated)
    edge_phase,_=clock_phase(measured_edges,edges)
    sample_phase,valid=clock_phase(measured.t,edges)
    period=float(np.median(np.diff(edges)))
    samples={name:dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        samples=int(len(s.t)),start_s=float(s.t[0]),stop_s=float(s.t[-1]),
        sample_step_ps=float(np.median(np.diff(s.t))*1e12),v_min=float(s.v.min()),v_max=float(s.v.max()))
        for name,path,s in [('measured',args.measured,measured),('clock',args.clock,clock),('simulated',args.simulated,simulated)]}
    ratios=np.arange(1,129)
    scores=np.array([coherence(edge_phase*r) for r in ratios])
    ranked=sorted(zip(ratios.tolist(),scores.tolist()),key=lambda pair:pair[1],reverse=True)
    report=dict(sources=samples,clock_period_ns=period*1e9,clock_frequency_mhz=1/period/1e6,
                clock_edges=int(len(edges)),external_clock_hysteresis=.1,
                measured_ratio_scan_top10=ranked[:10],cases=[],
                method='Rising edges at midpoint of P10/P90 with linear interpolation. Circular phase concentration R=abs(mean(exp(2*pi*i*phase))). Raw external clock edges with 10% hysteresis; no PLL. Source offsets are not fitted. All acquired samples in the clock overlap are retained. Two-UI images repeat a one-UI histogram for display only.',
                limits='Exploratory timing/eye reconstruction, not standards CDR/compliance. No negotiated PCIe rate or device setup record is available. Measured and simulated captures are different experiments. An eye opening alone cannot prove bit rate; harmonics can produce concentrated phases.')
    low=min(measured.v.min(),simulated.v.min());high=max(measured.v.max(),simulated.v.max())
    padding=(high-low)*.03;yrange=(low-padding,high+padding)

    def draw(ax,source,phase,ui_ps,title,bins_override=None):
        step=float(np.median(np.diff(source.t)))
        bins=max(4,min(128,int(round(ui_ps*1e-12/step))))
        if bins_override is not None:bins=bins_override
        voltage=source.v[valid] if source is measured and len(phase)==int(valid.sum()) else source.v
        hist,x,y=np.histogram2d(np.remainder(phase,1),voltage,bins=(bins,192),range=((0,1),yrange))
        hist=hist.T;density=hist/np.maximum(hist.sum(axis=0),1)
        doubled=np.concatenate([density,density],axis=1)
        image=ax.pcolormesh(np.linspace(0,2*ui_ps,2*bins+1),y,
            np.ma.masked_less_equal(doubled,0),cmap='turbo',norm=LogNorm(1e-5,1),shading='flat',rasterized=True)
        ax.set(xlim=(0,2*ui_ps),ylim=yrange,title=title,xlabel='Displayed time [ps]',ylabel='Voltage [V]')
        ax.grid(alpha=.17);return image

    plt.rcParams.update({'font.size':10,'axes.titlesize':11,'savefig.dpi':160})
    fig,axes=plt.subplots(2,3,figsize=(16,8),layout='constrained')
    for row,(ui_ps,ratio,label) in enumerate(((400.,25,'Gen1 hypothesis'),(125.,80,'Gen3 hypothesis'))):
        ideal=np.remainder(measured.t/(ui_ps*1e-12),1)
        referenced=np.remainder(sample_phase*ratio,1)
        sim_phase=np.remainder(simulated.t/(ui_ps*1e-12),1)
        values=dict(ui_ps=ui_ps,clock_ratio=ratio,inferred_ui_from_clock_ps=period*1e12/ratio,
            measured_ideal_R=coherence(measured_edges/(ui_ps*1e-12)),
            measured_external_R=coherence(edge_phase*ratio),simulated_ideal_R=coherence(simulated_edges/(ui_ps*1e-12)))
        report['cases'].append(values)
        draw(axes[row,0],measured,ideal,ui_ps,f'Measured, ideal fold {ui_ps:g} ps\nR = {values["measured_ideal_R"]:.4f}')
        draw(axes[row,1],measured,referenced,ui_ps,f'Measured, C2 / {ratio}\nR = {values["measured_external_R"]:.4f}')
        image=draw(axes[row,2],simulated,sim_phase,ui_ps,f'Simulated, ideal fold {ui_ps:g} ps\nR = {values["simulated_ideal_R"]:.4f}')
        axes[row,0].annotate(label,xy=(0,1),xycoords='axes fraction',xytext=(0,40),textcoords='offset points',weight='bold')
    fig.colorbar(image,ax=axes.ravel().tolist(),label='Conditional probability per voltage bin (log)')
    fig.suptitle('Same raw waveforms, two timing hypotheses — no amplitude normalization\nTwo-UI views; each row has its own physical time scale',fontsize=14)
    fig.savefig(out/'01_reconstructie_Gen1_vs_Gen3.png');fig.savefig(out/'01_reconstructie_Gen1_vs_Gen3.pdf');plt.close(fig)

    fig,axes=plt.subplots(1,2,figsize=(12,4),layout='constrained')
    draw(axes[0],measured,np.remainder(measured.t/1250e-12,1),1250,'Measured: ideal fold, 1250 ps')
    image=draw(axes[1],measured,np.remainder(sample_phase*8,1),1250,'Measured: C2 / 8, displayed UI 1250 ps')
    fig.colorbar(image,ax=axes.tolist(),label='Conditional probability per voltage bin (log)')
    fig.suptitle('1250 ps control — not the nominal UI of PCIe Gen1 or Gen3')
    fig.savefig(out/'02_control_1250ps.png');plt.close(fig)

    fig,ax=plt.subplots(figsize=(11,4),layout='constrained')
    ax.plot(ratios,scores,'.-',lw=1);ax.set(xlabel='Candidate UI per C2 clock period',ylabel='Rising-edge phase concentration R',ylim=(0,1),title='Measured raw C1 referenced to raw C2 — ratio scan')
    for ratio in (8,25,80):
        ax.axvline(ratio,ls='--',alpha=.5);ax.annotate(f'{ratio}: R={scores[ratio-1]:.3f}',(ratio,scores[ratio-1]),xytext=(5,12),textcoords='offset points')
    ax.grid(alpha=.2);fig.savefig(out/'03_scan_raport_clock.png');plt.close(fig)

    # The application's external-clock path maps fractional clock phase onto
    # the entered UI. Demonstrate why a nice eye alone does not verify time scale.
    fig,axes=plt.subplots(1,3,figsize=(15,4),layout='constrained')
    normalized=[]
    for ax,ui_ps in zip(axes,(125.,400.,1250.)):
        phase,voltage,_=fold_points(measured,ui_ps*1e-12,clock,80,None,.1)
        normalized.append(phase/(ui_ps*1e-12))
        image=draw(ax,measured,normalized[-1],ui_ps,f'C2 / 80 fixed; entered UI = {ui_ps:g} ps',bins_override=20)
    assert all(np.allclose(normalized[0],p,rtol=1e-10,atol=1e-10) for p in normalized[1:])
    assert np.allclose(normalized[0],np.remainder(sample_phase*80,1),rtol=1e-8,atol=1e-8)
    fig.colorbar(image,ax=axes.tolist(),label='Conditional probability per voltage bin (log)')
    fig.suptitle(f'Application control: clock ratio determines folding; entered UI scales displayed phase\nC2 / 80 physical interval approximately {period*1e12/80:.2f} ps')
    fig.savefig(out/'04_control_scalare_UI_clock_fix.png');plt.close(fig)
    report['application_external_clock_normalizes_phase_to_entered_ui']=True
    (out/'rezultate.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (out/'scan_raport_clock.csv').write_text('UI_per_clock,R\n'+''.join(f'{r},{v:.12g}\n' for r,v in zip(ratios,scores)),encoding='utf-8')
    shutil.copy2(__file__,out/'reconstruct.py')
    print(json.dumps(report,indent=2));print('OUTPUT',out)


if __name__=='__main__':main()
