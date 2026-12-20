import contextlib,io
# reruns main script for shared functions; then supplementary calculations
with contextlib.redirect_stdout(io.StringIO()):
    from run import *
rows=[]; decomp=[]; expanded=[]
for country,period,tr,te,kind in cases:
    pol,_,_,_,_=fit(tr,.95); H=hi(te,.95); s=slot(te.index)
    wk=te.index.dayofweek<5
    for j,r in enumerate(te.columns):
        h=H[:,j];b=A[pol['local_weekday'],s].astype(bool); a=A[pol['local_weekly'],s].astype(bool)
        den=h.sum()
        decomp.append(dict(country=country,test=period,region=r,weekday_change_pp=100*((h&a&wk).sum()-(h&b&wk).sum())/den,weekend_gain_pp=100*(h&a&~wk).sum()/den,total_gain_pp=100*((h&a).sum()-(h&b).sum())/den))
    # Expanded feasible allocations, still common non-wrapping daytype windows.
    E=[(ws,wl,es,el) for wl,el in [(13,0),(11,5),(9,10),(7,15),(5,20)] for ws in range(25-wl) for es in (range(25-el) if el else [0])]
    EA=np.array([sched(z) for z in E],int); cx=EA@counts(hi(tr,.95),tr.index); cte=EA@counts(H,te.index); i0=E.index(BASE)
    ix=max(range(len(E)),key=lambda k:(cx[k,0],-abs(E[k][0]-9),-E[k][3],-E[k][2],E[k]))
    feas=np.flatnonzero((cx[:,1:]>=cx[i0,1:]).all(axis=1)); safe=max(feas,key=lambda k:(cx[k,0],-abs(E[k][0]-9),-E[k][3]))
    den=H.sum(axis=0)
    for label,k in [('expanded_weekly',ix),('expanded_screen',safe)]:
        for j,r in enumerate(te.columns):
            expanded.append(dict(country=country,test=period,region=r,policy=label,n_candidates=len(E),n_feasible=len(feas),schedule=str(E[k]),coverage=100*cte[k,j]/den[j],delta_pp=100*(cte[k,j]-cte[i0,j])/den[j]))
# Historical India rolling estimates are supplemental, not country-independent replication.
for y in [2020,2021,2022,2023]:
    tr=ind.loc[str(y-1)];te=ind.loc[str(y)];pol,_,_,nf,_=fit(tr,.95);h=hi(te,.95); c=A@counts(h,te.index); den=h.sum(axis=0)
    for label in ['local_weekly','local_screen','thai_weekly','local_weekday','local_mean']:
        p=pol[label];dh=100*(c[p]-c[ix0])/den
        a=A[p,slot(te.index)].astype(bool); b=A[ix0,slot(te.index)].astype(bool); low,high=ci(h[:,0],a,b,te.index)
        rows.append(dict(test=y,policy=label,schedule=str(CANDS[p]),national_delta_pp=dh[0],ci_low=low,ci_high=high,worst_regional_delta_pp=min(dh[1:]),regions_negative=int((dh[1:]<0).sum()),feasible_screen=nf))
for name,x in [('india_rolling_exploratory',rows),('decomposition',decomp),('expanded_candidates_exploratory',expanded)]:pd.DataFrame(x).to_csv(OUT/f'{name}.csv',index=False)
print(pd.DataFrame(decomp).query("region=='system'").round(2).to_string(index=False)); print(pd.DataFrame(rows).query("policy in ['local_weekly','local_screen']").round(2).to_string(index=False)); print(pd.DataFrame(expanded).query("region=='system'").round(2).to_string(index=False))
