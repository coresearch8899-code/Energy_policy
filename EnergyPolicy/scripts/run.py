"""Observed load/calendar screening; no demand response or causal inference."""
from pathlib import Path
import hashlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent.parent
OUT=P/'results'; OUT.mkdir(exist_ok=True)
D=P/'data'
BASE=(9,13,0,0)
TH_WEEK=(13,11,19,5)
TH_SAFE=(10,13,0,0)
CANDS=[(ws,wl,es,el) for wl,el in [(13,0),(11,5),(9,10)] for ws in range(25-wl) for es in (range(25-el) if el else [0])]
assert len(CANDS)==532 and all(5*s[1]+2*s[3]==65 for s in CANDS)
slots=np.arange(48)
def slot(i):return i.hour.to_numpy()+24*(i.dayofweek.to_numpy()>=5)
def sched(s):
    ws,wl,es,el=s
    return ((slots>=ws)&(slots<ws+wl))|((slots>=24+es)&(slots<24+es+el))
A=np.array([sched(s) for s in CANDS],dtype=int)
ix0=CANDS.index(BASE)
wkidx=np.array([i for i,s in enumerate(CANDS) if s[3]==0])
rng=np.random.default_rng(42)
def load_th(y):
    p=D/f'system_{y}.csv'
    assert hashlib.md5(p.read_bytes()).hexdigest()=={2023:'426d0db764f75780f589a8aeb6b1ef65',2024:'5c1f09d6641ad6addb6f282f981e808a'}[y]
    d=pd.read_csv(p); d['orig']=pd.to_datetime(d.datetime,format='mixed',dayfirst=True);d['t']=d.orig.dt.round('h');d['offset']=(d.orig-d.t).abs().dt.total_seconds()/60
    d=d[d.t.dt.year.eq(y)&d.offset.le(5)].sort_values('offset',kind='stable').drop_duplicates('t').set_index('t').sort_index()
    reg=['north','south','metropolitan','central','northeast']; x=d[[r+'_demand' for r in reg]].copy();x.columns=reg
    x=x.reindex(pd.date_range(f'{y}-01-01',f'{y+1}-01-01',freq='h',inclusive='left'))
    x.loc[~(x.notna().all(axis=1)&x.gt(0).all(axis=1)),:]=np.nan
    x.insert(0,'system',x.sum(axis=1,min_count=5));return x
def load_csv(p):
    d=pd.read_csv(p,parse_dates=['datetime']).set_index('datetime').sort_index()
    d=d.rename(columns={'national':'system','system_total':'system'})
    return d[['system']+[c for c in d if c!='system']]
th={y:load_th(y) for y in [2023,2024]}
ind=load_csv(D/'india_hourly_load_2019_2024.csv')
br={y:load_csv(D/f'brazil_hourly_load_{y}.csv') for y in [2023,2024,2025]}
for d in [ind,*br.values()]:
    assert d.index.is_unique and (d.index.to_series().diff().dropna()==pd.Timedelta(hours=1)).all()
    assert d.gt(0).all().all() and d.notna().all().all()
cases=[('Thailand','2024',th[2023],th[2024],'exploratory'),('India','2023',ind.loc['2022'],ind.loc['2023'],'external'),('India','2024 Jan-Apr',ind.loc['2022'],ind.loc['2024'],'external_partial'),('Brazil','2024',br[2023],br[2024],'external'),('Brazil','2025',br[2023],br[2025],'external')]
def hi(d,q):return (d>=d.quantile(q)).to_numpy()
def counts(h,i):
    s=slot(i);return np.stack([h[s==k].sum(axis=0) for k in slots])
def choose(C, eligible, constrained=False):
    # Original weekly tie rule; no-loss uses previous stable order on remaining ties.
    if constrained:return max(eligible,key=lambda i:(C[i,0],-abs(CANDS[i][0]-9),-CANDS[i][3]))
    return max(eligible,key=lambda i:(C[i],-abs(CANDS[i][0]-9),-CANDS[i][3],-CANDS[i][2],CANDS[i]))
def fit(d,q):
    H=hi(d,q); C=A@counts(H,d.index)
    wf=choose(C[:,0],wkidx); opt=choose(C[:,0],range(len(CANDS)))
    eligible=np.flatnonzero((C[:,1:]>=C[ix0,1:]).all(axis=1))
    safe=choose(C,eligible,True)
    estrong=np.flatnonzero((C[:,1:]>=C[wf,1:]).all(axis=1))
    safe2=choose(C,estrong,True)
    mean=counts(d.fillna(0).to_numpy(),d.index)
    # average over weeks not average day type: total expected load covered.
    mp=choose((A@mean)[:,0],range(len(CANDS)))
    return {'reference':ix0,'thai_weekly':CANDS.index(TH_WEEK),'thai_screen':CANDS.index(TH_SAFE),'local_weekday':wf,'local_weekly':opt,'local_screen':safe,'local_screen_vs_weekday':safe2,'local_mean':mp},[choose(C[:,j],range(len(CANDS))) for j in range(C.shape[1])],C,len(eligible),len(estrong)
def ci(h,a,b,i):
    f=pd.DataFrame({'n':h.astype(int),'diff':h.astype(int)*(a.astype(int)-b.astype(int))},index=i)
    block=f.groupby(i.to_period('W')).sum().to_numpy(); inds=rng.integers(len(block),size=(2000,len(block)))
    z=block[inds].sum(axis=1); x=100*z[:,1]/np.where(z[:,0]>0,z[:,0],np.nan)
    return np.nanquantile(x,[.025,.975])
rows=[]; contrasts=[]; frontier=[]; sens=[]; mech=[]; audit=[]
for country,period,tr,te,kind in cases:
    audit.append(dict(country=country,test=period,kind=kind,train_start=str(tr.index.min()),train_end=str(tr.index.max()),test_start=str(te.index.min()),test_end=str(te.index.max()),train_valid=int(tr.notna().all(axis=1).sum()),test_valid=int(te.notna().all(axis=1).sum()),regions=len(te.columns)-1))
    fit95=fit(tr,.95)
    for q in [.90,.95,.99]:
        fitq=fit(tr,q)
        for mode,F in [('refit_quantile',fitq),('fixed_Q95',fit95)] if q!=.95 else [('refit_quantile',fitq)]:
            pol,regpol,ct,nf,ns=F
            H=hi(te,q); Htr=hi(tr,.95 if mode=='fixed_Q95' else q); slots_te=slot(te.index); C=A@counts(H,te.index); den=H.sum(axis=0)
            for j,r in enumerate(te.columns):
                choices={**pol,'regional_weekly':regpol[j]}; h=H[:,j]; b=A[ix0,slots_te].astype(bool)
                for label,p in choices.items():
                    a=A[p,slots_te].astype(bool); score=100*C[p,j]/den[j]; delta=100*(C[p,j]-C[ix0,j])/den[j]; low,high=ci(h,a,b,te.index) if mode=='refit_quantile' else (np.nan,np.nan)
                    rows.append(dict(country=country,test=period,kind=kind,q=q,mode=mode,region=r,policy=label,schedule=str(CANDS[p]),top_hours=den[j],covered=C[p,j],coverage=score,delta_pp=delta,ci_low=low,ci_high=high,scheduled_hours=int(a.sum()),feasible_screen=nf,feasible_vs_weekday=ns))
                if mode=='refit_quantile':
                    for aa,bb in [('local_weekly','local_weekday'),('local_weekly','local_screen'),('local_weekly','local_mean'),('regional_weekly','local_weekly'),('local_screen_vs_weekday','local_weekday')]:
                        p,bp=choices[aa],choices[bb]; a=A[p,slots_te].astype(bool);b=A[bp,slots_te].astype(bool);low,high=ci(h,a,b,te.index)
                        contrasts.append(dict(country=country,test=period,q=q,region=r,comparison=aa+' - '+bb,delta_pp=100*(C[p,j]-C[bp,j])/den[j],ci_low=low,ci_high=high))
                if q==.95:
                    mech.append(dict(country=country,test=period,region=r,train_weekend_tail_pct=100*Htr[tr.index.dayofweek>=5,j].sum()/Htr[:,j].sum(),test_weekend_tail_pct=100*H[te.index.dayofweek>=5,j].sum()/den[j],test_tail_outside_reference_pct=100*(den[j]-C[ix0,j])/den[j]))
            if q==.95:
                # Full design surface: train used for selection; test for retrospective diagnosis only.
                trden=Htr.sum(axis=0)
                for k,s in enumerate(CANDS):
                    frontier.append(dict(country=country,test=period,schedule=str(s),train_system=100*ct[k,0]/trden[0],train_worst_regional_delta=min(100*(ct[k,1:]-ct[ix0,1:])/trden[1:]),test_system=100*C[k,0]/den[0],test_worst_regional_delta=min(100*(C[k,1:]-C[ix0,1:])/den[1:])))
                # complete calendar weeks (threshold remains whole evaluation period); and fixed +/-1 hour clock perturbation, no refit.
                week=pd.Series(te.notna().all(axis=1).to_numpy(),index=te.index).groupby(te.index.to_period('W')).sum()
                complete=te.index.to_period('W').isin(week[week==168].index)
                for offset in [-1,0,1]:
                    st=slot(te.index+pd.Timedelta(hours=offset))
                    for label,p in pol.items():
                        a=A[p,st].astype(bool);b=A[ix0,st].astype(bool)
                        for j,r in enumerate(te.columns):
                            h=H[:,j]
                            sens.append(dict(country=country,test=period,region=r,policy=label,clock_offset=offset,all_delta=100*((h&a).sum()-(h&b).sum())/h.sum(),complete_week_delta=100*((h&a&complete).sum()-(h&b&complete).sum())/(h&complete).sum(),complete_weeks=int(complete.sum()/168)))
for name,x in [('audit',audit),('coverage',rows),('contrasts',contrasts),('candidate_surface',frontier),('sensitivity',sens),('mechanism',mech)]:pd.DataFrame(x).to_csv(OUT/f'{name}.csv',index=False)
r=pd.DataFrame(rows);m=r.query("q==.95 and region=='system' and mode=='refit_quantile'").pivot(index=['country','test'],columns='policy',values='coverage')
print(m.round(2).to_string());print(r.query("q==.95 and mode=='refit_quantile' and policy in ['local_weekly','local_screen','local_screen_vs_weekday']")[['country','test','region','policy','schedule','delta_pp','ci_low','ci_high']].round(2).to_string(index=False))
fig,ax=plt.subplots(figsize=(11,5));m[['reference','thai_weekly','local_weekday','local_weekly','local_screen']].plot.bar(ax=ax);ax.set_ylabel('Top 5% load hours covered (%)');ax.set_xlabel('');ax.set_ylim(0,105);ax.legend(fontsize=8);ax.tick_params(axis='x',rotation=0);fig.tight_layout();fig.savefig(OUT/'external_coverage.png',dpi=180);plt.close(fig)
