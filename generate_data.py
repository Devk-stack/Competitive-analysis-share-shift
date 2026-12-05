"""Simulated B2B energy-storage market: ~1.3M deals, 10 vendors, 6 regions, 3 segments, 3 products, Jan 2023 - Nov 2026.
Planted story: a low-price entrant (Voltaic) starts winning in Commercial deals in the South and West from 2025, mostly at the expense of Northwind (the client).
ALL DATA ARE SIMULATED. Vendor names are fictional."""
import numpy as np, pandas as pd, os
HERE=os.path.dirname(os.path.abspath(__file__)); rng=np.random.default_rng(13)
V=["Northwind","Helio","Voltaic","Brightcell","Apex Grid","Cobalt","Ironwood","Meridian","Zenith","Tallgrass"]
base_w=np.array([.19,.17,.00,.12,.11,.10,.09,.08,.07,.07]); pidx=np.array([1.00,1.08,.88,1.02,.99,.96,1.04,.97,1.01,.94]); E=3.0
REG=["Northeast","Southeast","South Central","Midwest","Mountain","West"]; SEG=["Commercial","Industrial","Utility"]; PRD=["Standard","Pro","Max"]
pbase=dict(zip(PRD,[300,340,390])); months=pd.period_range("2023-01","2026-11",freq="M"); T=len(months)
N=1_300_000; mi=rng.choice(T,N,p=np.linspace(.8,1.25,T)/np.linspace(.8,1.25,T).sum()); ri=rng.integers(0,6,N); si=rng.choice(3,N,p=[.5,.3,.2]); pi=rng.choice(3,N,p=[.5,.3,.2])
# vendor weights per month/region/segment
W=np.tile(base_w,(T,6,3,1)).astype(float)
for t in range(T):
    ramp=np.clip((t-24)/18,0,1)               # Voltaic enters Jan 2025, ramps over 18 months
    for r in (2,5):                           # South Central, West
        W[t,r,0,2]=.16*ramp; W[t,r,0,0]*=1-.55*ramp
    for r in (1,4):                           # Southeast, Mountain: smaller effect
        W[t,r,0,2]=.06*ramp; W[t,r,0,0]*=1-.2*ramp
    W[t,:,1,2]=.025*ramp; W[t,:,2,2]=.0
# vendor price relative (log), apply elasticity: weight * exp(-E*ln(p/mean))
trend=(1-.04)**(np.arange(T)/12)
price_mult=np.array([pbase[p] for p in PRD])[pi]*trend[mi]
vp=pidx[None,:]*np.exp(rng.normal(0,.02,(N,1)))   # per-deal vendor-price shock common
PS=rng.normal(0,.05,(T,10)); PS[:,2]=PS[:,2]*0.5            # vendor-month price promotions / surcharges
Wd=W[mi,ri,si,:]*np.exp(-E*(np.log(pidx)[None,:]+PS[mi])); Wd/=Wd.sum(1,keepdims=True)
u=rng.random(N)[:,None]; win=(u>np.cumsum(Wd,1)).sum(1).clip(0,9)
price=price_mult*pidx[win]*np.exp(PS[mi,win])*np.exp(rng.normal(0,.05,N)); mwh=np.exp(rng.normal(np.log(0.1),.9,N))*np.array([.6,1,2.5])[si]
df=pd.DataFrame(dict(deal_id=np.arange(N),month=months.astype(str)[mi],region=np.array(REG)[ri],segment=np.array(SEG)[si],product=np.array(PRD)[pi],
    vendor=np.array(V)[win],price_per_kwh=price.round(2),mwh=mwh.round(2)))
# dirty rows
d=rng.choice(N,6000,replace=False); df.loc[d[:2000],"price_per_kwh"]=-1; df.loc[d[2000:4000],"vendor"]=None; df=pd.concat([df,df.iloc[d[4000:]]]) # duplicates
df.to_csv(os.path.join(HERE,"data_raw","deals.csv"),index=False); print(len(df),"rows")
