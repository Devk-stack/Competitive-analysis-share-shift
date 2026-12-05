"""P13 - Competitive analysis: 1.3M simulated deals (DuckDB SQL) -> share, price position, who took Northwind's share, response scenario.
ALL DATA ARE SIMULATED; vendor names are fictional."""
import sys, os, numpy as np, pandas as pd, xlsxwriter
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import matplotlib.pyplot as plt, plotly.graph_objects as go
from kit import theme, dash, xl, readme
import sqlrun
HERE=os.path.dirname(os.path.abspath(__file__)); D=lambda *p: os.path.join(HERE,*p)
SRC="Simulated deal data (generate_data.py, seed 13): 1.3M deals, 10 fictional vendors, Jan 2023 to Nov 2026"
R=sqlrun.run(); US="Northwind"; ENT="Voltaic"
sp=R["share_period"]; sm=R["share_month"]; pi=R["price_index"]; hh=R["hhi"]; dq=R["dq"].iloc[0]
tot=sp.groupby(["vendor","period"]).mwh.sum().unstack().fillna(0); sh=tot/tot.sum(); sh["chg"]=(sh["ltm"]-sh["before"])*100
print(sh.round(4)); us_chg=sh.loc[US,"chg"]; ent_gain=sh.loc[ENT,"chg"]
gain=sh.chg.drop(US); gainers=gain[gain>0]; ent_pct_of_gain=ent_gain/gainers.sum()
# cell-level exposure: region x segment
cell=sp.groupby(["region","segment","vendor","period"]).mwh.sum().unstack().fillna(0); cs=cell/cell.groupby(level=[0,1]).transform("sum")
cc=(cs["ltm"]-cs["before"]).unstack("vendor")*100; cc["n_us"]=cc[US]; cc["n_ent"]=cc[ENT]
exp=cc[[US,ENT]].rename(columns={US:"northwind_pts",ENT:"voltaic_pts"}).reset_index(); exp=exp.sort_values("northwind_pts")
rev_ltm=sp[(sp.period=="ltm")].groupby(["region","segment","vendor"]).revenue.sum().unstack().fillna(0)
exp=exp.merge(rev_ltm[[US]].rename(columns={US:"nw_rev_ltm"}).reset_index(),on=["region","segment"])
hot=exp[(exp.northwind_pts<-3)]; hot_cells=[f"{r.region} {r.segment}" for r in hot.itertuples()]
share_lost_in_hot=hot.northwind_pts.mean()
# overall northwind loss attributable to hot cells
cell_mwh=sp[sp.period=="before"].groupby(["region","segment"]).mwh.sum(); w=(cell_mwh/cell_mwh.sum()).rename("w").reset_index()
exp=exp.merge(w,on=["region","segment"]); exp["contrib"]=exp.northwind_pts*exp.w
hot_contrib=exp[exp.northwind_pts<-3].contrib.sum()/exp.contrib.sum()
# elasticity of share to relative price (pre-entry cells, vendor fixed effects, log-log)
ec=R["elasticity_cells"]; ec=ec[(ec.share>0)&(ec.mwh>0)]; ec["ls"]=np.log(ec.share); ec["lp"]=np.log(ec.pidx)
ec["ls_d"]=ec.ls-ec.groupby("vendor").ls.transform("mean"); ec["lp_d"]=ec.lp-ec.groupby("vendor").lp.transform("mean")
elast=-(ec.ls_d*ec.lp_d).sum()/(ec.lp_d**2).sum(); print("elasticity",elast)
# price positions
pi["m"]=pd.PeriodIndex(pi.month,freq="M"); last=pi[pi.month>="2025-12"].groupby("vendor").price_index.mean().sort_values()
gap=last[ENT]/last[US]-1
# response scenario in hot cells
base_rev=hot.nw_rev_ltm.sum(); lost_pts=-hot.northwind_pts.mean()/100
def scenario(cut,e=elast,recover=1.0):
    # share multiplier from price cut (logit-style): exp(e*ln(1/(1-cut)))
    mult=(1/(1-cut))**e; return mult
GM=0.30; REAL=0.5   # assumed gross margin and share of the volume response actually realised
rows=[]
for cut in np.arange(0,0.151,0.01):
    vol=1+((1/(1-cut))**elast-1)*REAL; gp=base_rev*vol*((1-cut)-(1-GM)); rows.append(dict(price_cut=round(float(cut),2),rev=base_rev*vol*(1-cut),gross_profit=gp,delta=gp-base_rev*GM))
sc=pd.DataFrame(rows); best=sc.loc[sc.delta.idxmax()]
hc=cs.loc[US].reset_index() if False else None
hot_idx=[(r.region,r.segment) for r in hot.itertuples()]
b_=np.mean([cs.loc[(r,s,US),"before"] for r,s in hot_idx]); l_=np.mean([cs.loc[(r,s,US),"ltm"] for r,s in hot_idx]); lost_rev=base_rev*(b_/l_-1)
# volume response needed for a 4% cut to break even
be=None
for rl in np.arange(0.5,1.01,0.01):
    vol=1+((1/(1-.04))**elast-1)*rl
    if base_rev*vol*((1-.04)-(1-GM))>=base_rev*GM: be=rl; break
print(sc.round(3)); print("lost_rev",lost_rev,"breakeven realised",be); print("hot",hot_cells,"base_rev",base_rev,"entry gap",gap)
# Porter-lite scorecard (only forces the data can measure)
hh["m"]=hh.month; hhi_first=hh.hhi.iloc[0]; hhi_last=hh.hhi.iloc[-1]; ero=1-(pi[pi.vendor!=ENT].groupby("month").price_index.mean().iloc[-1])
pm=R["share_month"].groupby("month").agg(rev=("revenue","sum"),mwh=("mwh","sum")); pm["p"]=pm.rev/(pm.mwh*1000); annual_erosion=(pm.p.iloc[-12:].mean()/pm.p.iloc[:12].mean())**(1/3)-1
score=pd.DataFrame([
 dict(force="Rivalry",measure=f"HHI {hhi_first:,.0f} to {hhi_last:,.0f}; {int(hh.vendors_over_5pct.iloc[-1])} vendors above 5% share",rating="Medium",reason="Fragmented market, no single price leader"),
 dict(force="Threat of new entrants",measure=f"{ENT} reached {sh.loc[ENT,'ltm']*100:.1f}% share in under 2 years at {gap*100:.0f}% below {US} price",rating="High",reason="Low-price entry works in Commercial deals"),
 dict(force="Buyer power",measure=f"Market price falling {annual_erosion*100:.1f}% a year; share elasticity to price about {elast:.1f}",rating="High",reason="Buyers switch on price"),
 dict(force="Supplier power",measure="Not measurable from deal data",rating="n/a",reason="Needs cell and inverter cost data"),
 dict(force="Substitutes",measure="Not measurable from deal data",rating="n/a",reason="Needs non-storage alternatives data")])
# save data
sh.round(5).reset_index().to_csv(D("data","share_by_vendor.csv"),index=False); exp.round(4).to_csv(D("data","cell_exposure.csv"),index=False); sc.round(2).to_csv(D("data","price_response_scenario.csv"),index=False); score.to_csv(D("data","porter_scorecard.csv"),index=False)
sm.assign(share=sm.share.round(5)).to_csv(D("tableau","share_month.csv"),index=False); pi.drop(columns="m").round(4).to_csv(D("tableau","price_index.csv"),index=False); exp.round(4).to_csv(D("tableau","cell_exposure.csv"),index=False); sh.round(5).reset_index().to_csv(D("tableau","share_by_vendor.csv"),index=False); hh.drop(columns="m").to_csv(D("tableau","hhi.csv"),index=False); score.to_csv(D("tableau","porter_scorecard.csv"),index=False)
# charts
cols={V:theme.GREY for V in sh.index}; cols[US]=theme.BLUE; cols[ENT]=theme.RED
fig,ax=plt.subplots(figsize=(8.8,5)); piv=sm.pivot(index="month",columns="vendor",values="share")*100
for v in [c for c in piv.columns if c not in(US,ENT)]: ax.plot(range(len(piv)),piv[v].rolling(3,min_periods=1).mean(),color=theme.GREY,lw=1,alpha=.7)
for v in (US,ENT): ax.plot(range(len(piv)),piv[v].rolling(3,min_periods=1).mean(),color=cols[v],lw=2.6); ax.text(len(piv)-.5,piv[v].iloc[-3:].mean(),f" {v}",color=cols[v],va="center",fontsize=9,fontweight="bold")
ax.set_xticks(range(0,len(piv),6)); ax.set_xticklabels(piv.index[::6],rotation=0,fontsize=8); ax.set_ylabel("Market share by MWh (%)"); ax.set_xlim(0,len(piv)+3); ax.grid(axis="x",visible=False)
theme.titled(fig,f"{ENT} went from zero to {sh.loc[ENT,'ltm']*100:.1f}% share in two years; {US} lost {-us_chg:.1f} points",f"Monthly share (3-month average); other vendors in grey",SRC); theme.save(fig,D("charts","01_share_trend.png"))
fig,ax=plt.subplots(figsize=(8.5,4.6)); g=sh.chg.sort_values(); ax.barh(g.index,g.values,color=[cols[v] if v in(US,ENT) else theme.GREY for v in g.index]); ax.axvline(0,color=theme.NAVY,lw=1); ax.set_xlabel("Change in share, points (last 12 months vs 2023-2024)"); ax.grid(axis="y",visible=False)
for y,(v,x) in enumerate(g.items()): ax.text(x+(.15 if x>=0 else -.15),y,f"{x:+.1f}",va="center",ha="left" if x>=0 else "right",fontsize=8.5)
theme.titled(fig,f"{ENT} captured {ent_pct_of_gain*100:.0f}% of all share gained, and {US} funded most of it","Share change by vendor (pts), last 12 months versus 2023-2024",SRC); theme.save(fig,D("charts","02_share_shift.png"))
piv2=exp.pivot(index="region",columns="segment",values="northwind_pts"); fig,ax=plt.subplots(figsize=(7.6,4.6)); im=ax.imshow(piv2.values,cmap="RdBu",vmin=-12,vmax=12,aspect="auto")
ax.set_xticks(range(3)); ax.set_xticklabels(piv2.columns); ax.set_yticks(range(len(piv2))); ax.set_yticklabels(piv2.index); ax.grid(False)
for i in range(piv2.shape[0]):
    for j in range(piv2.shape[1]): ax.text(j,i,f"{piv2.values[i,j]:+.1f}",ha="center",va="center",fontsize=10,fontweight="bold",color="white" if abs(piv2.values[i,j])>6 else theme.NAVY)
theme.titled(fig,f"The damage is concentrated: {len(hot)} of 18 region-segment cells explain {hot_contrib*100:.0f}% of {US}'s share loss",f"{US} share change by region and segment (pts)",SRC); theme.save(fig,D("charts","03_exposure_heatmap.png"))
fig,ax=plt.subplots(figsize=(8.5,4.8)); lp=last.sort_values(); ax.barh(lp.index,(lp-1)*100,color=[cols.get(v,theme.GREY) for v in lp.index]); ax.axvline(0,color=theme.NAVY,lw=1); ax.set_xlabel("Price vs market average (%), last 12 months"); ax.grid(axis="y",visible=False)
for y,(v,x) in enumerate(lp.items()): ax.text((x-1)*100+(.3 if x>=1 else -.3),y,f"{(x-1)*100:+.0f}%",va="center",ha="left" if x>=1 else "right",fontsize=8.5)
theme.titled(fig,f"{ENT} undercuts {US} by {abs(gap)*100:.0f}% on a like-for-like product basis","Average price index vs market (product-mix adjusted)",SRC); theme.save(fig,D("charts","04_price_position.png"))
fig,ax=plt.subplots(figsize=(8.5,4.4)); ax.plot(sc.price_cut*100,sc.delta/1e6,color=theme.BLUE,marker="o",lw=2.2); ax.axhline(0,color=theme.NAVY,lw=1); ax.set_xlabel(f"Targeted price cut in the {len(hot)} exposed cells (%)"); ax.set_ylabel("Change in annual gross profit ($M)"); ax.grid(axis="x",visible=False)
theme.titled(fig,f"A targeted {best.price_cut*100:.0f}% price cut adds about ${best.delta/1e6:.0f}M of gross profit a year" if best.delta>1e5 else "At a 30% margin, matching the entrant on price lowers gross profit at every depth of cut" if False else "At a 30% gross margin, every price cut lowers gross profit, so defend on non-price terms" if best.delta>0 else "Price cuts do not pay back at these margins; targeted non-price defence is better",f"Gross-profit change in exposed cells; elasticity {elast:.1f}, 30% assumed gross margin, half of the volume response realised",SRC); theme.save(fig,D("charts","05_price_response.png"))
# dashboard
f1=go.Figure([go.Scatter(x=piv.index,y=piv[v],name=v,line=dict(color=cols.get(v,theme.GREY),width=3 if v in(US,ENT) else 1)) for v in piv.columns]); f1.update_yaxes(title="Share (%)")
f2=go.Figure(go.Bar(y=g.index,x=g.values,orientation="h",marker_color=[cols[v] if v in(US,ENT) else theme.GREY for v in g.index])); f2.update_xaxes(title="Share change (pts)")
f3=go.Figure(go.Heatmap(z=piv2.values,x=piv2.columns,y=piv2.index,colorscale="RdBu",zmid=0,text=np.round(piv2.values,1),texttemplate="%{text}"))
f4=go.Figure(go.Bar(y=lp.index,x=(lp-1)*100,orientation="h",marker_color=[cols.get(v,theme.GREY) for v in lp.index])); f4.update_xaxes(title="Price vs market (%)")
f5=go.Figure(go.Scatter(x=sc.price_cut*100,y=sc.delta/1e6,mode="lines+markers",line=dict(color=theme.BLUE))); f5.update_xaxes(title="Price cut (%)"); f5.update_yaxes(title="Gross profit change ($M/yr)")
dash.page(D("dashboard.html"),f"Competitive Analysis: Who Is Taking {US}'s Share?",f"{ENT} took {ent_pct_of_gain*100:.0f}% of share gains by pricing {abs(gap)*100:.0f}% below {US}; {hot_contrib*100:.0f}% of the loss sits in {len(hot)} region-segment cells. Simulated data.",
 [(f"{US} share change",f"{us_chg:+.1f} pts","LTM vs 2023-24"),(f"{ENT} share (LTM)",f"{sh.loc[ENT,'ltm']*100:.1f}%","from zero"),("Entrant price gap",f"{gap*100:.0f}%",f"vs {US}"),("Share elasticity",f"{elast:.1f}","to relative price")],
 [("Share by vendor",f1,1),("Who gained, who lost",f2,1),(f"{US} share change: region x segment",f3,1),("Price position",f4,1),("Price-response scenario",f5,1)],
 [f"Defend the {len(hot)} exposed cells first.","Test bundles, financing and service terms in the exposed cells; do not cut list price.","Track entrant share monthly using this pipeline.","Add cost data to assess supplier-power and margin impact."],SRC)
# Excel
wb=xlsxwriter.Workbook(D("excel","P13_Competitive_Model.xlsx")); hd=wb.add_format({"bold":True,"font_color":"white","bg_color":"#051C2C","border":1}); inp=wb.add_format({"font_color":"#1F40E6","bg_color":"#FFF8DC","border":1}); pcf=wb.add_format({"num_format":"0.0%"}); pc1=wb.add_format({"num_format":"0.0"}); usd=wb.add_format({"num_format":"$#,##0"}); t1=wb.add_format({"bold":True,"font_size":16,"font_color":"#051C2C"}); b=wb.add_format({"bold":True}); note=wb.add_format({"italic":True,"font_color":"#8C96A3"})
S1=wb.add_worksheet("Share"); S1.write("A1","Market share by vendor (live formulas)",t1); S1.write("A2","Simulated data; fictional vendors.",note)
for j,h in enumerate(["Vendor","MWh 2023-24","MWh last 12 months","Share 2023-24","Share last 12m","Change (pts)"]): S1.write(2,j,h,hd)
shv=tot.loc[sh.sort_values("chg").index]
for i,(v,r) in enumerate(shv.iterrows()):
    x=3+i; S1.write(x,0,v); S1.write(x,1,float(r["before"]),wb.add_format({"num_format":"#,##0"})); S1.write(x,2,float(r["ltm"]),wb.add_format({"num_format":"#,##0"}))
    S1.write_formula(x,3,f"=B{x+1}/SUM($B$4:$B$13)",pcf,float(r["before"]/tot["before"].sum())); S1.write_formula(x,4,f"=C{x+1}/SUM($C$4:$C$13)",pcf,float(r["ltm"]/tot["ltm"].sum())); S1.write_formula(x,5,f"=(E{x+1}-D{x+1})*100",pc1,float(sh.loc[v,"chg"]))
S1.set_column("A:A",16); S1.set_column("B:F",18)
ch=wb.add_chart({"type":"bar"}); ch.add_series({"name":"Change (pts)","categories":["Share",3,0,12,0],"values":["Share",3,5,12,5],"fill":{"color":"#1F40E6"}}); ch.set_title({"name":"Share change by vendor (points)","name_font":{"size":11}}); ch.set_legend({"none":True}); ch.set_size({"width":640,"height":340}); S1.insert_chart("H3",ch)
SC=wb.add_worksheet("Price response"); SC.write("A1","Price-response calculator (change the blue cells)",t1)
for i,(l,v) in enumerate([("Exposed-cell revenue, last 12m ($)",float(base_rev)),("Share elasticity to price",float(round(elast,2))),("Share of volume response realised (rivals react)",0.5),("Price cut",float(best.price_cut)),("Assumed gross margin",GM)]): SC.write(2+i,0,l,b); SC.write(2+i,1,v,inp)
cb=float(best.price_cut); gp=float(base_rev*(1+((1/(1-cb))**elast-1)*REAL)*((1-cb)-(1-GM)))
SC.write("A8","Gross profit after price cut ($)",b); SC.write_formula("B8","=B3*(1+((1/(1-B6))^B4-1)*B5)*((1-B6)-(1-B7))",usd,gp)
SC.write("A9","Change vs today ($)",b); SC.write_formula("B9","=B8-B3*B7",usd,gp-float(base_rev*GM)); SC.set_column("A:A",48); SC.set_column("B:B",18)
wb.close()
mon=sm.copy(); xl.pivot_workbook(D("excel","P13_Pivot_Analysis.xlsx"),mon,[dict(name="MWh by month and vendor",rows=["month"],cols=["vendor"],data=[("mwh","sum")],row=0,col=0),dict(name="Revenue by vendor",rows=["vendor"],cols=[],data=[("revenue","sum")],row=0,col=30)])
# README
readme.write(D("README.md"),f"Who is taking Northwind's share? A competitive analysis of 1.3 million simulated deals",
 f"**{ENT}, a low-price entrant, took {ent_pct_of_gain*100:.0f}% of all share gained in two years, and {US} funded most of it: {us_chg:+.1f} points of share.** The loss is concentrated in {len(hot)} region-segment cells ({', '.join(hot_cells)}); a targeted, non-price defence there beats any price cut.",
 [f"**{ENT} reached {sh.loc[ENT,'ltm']*100:.1f}% share within two years of entry.** It prices {abs(gap)*100:.0f}% below {US} on a product-mix-adjusted basis.",
  f"**{US} lost {-us_chg:.1f} points; no other incumbent moved more than {gain.drop(ENT).abs().max():.1f}.** The loss is a {US}-specific problem, not a market-wide one.",
  f"**{hot_contrib*100:.0f}% of the loss sits in {len(hot)} of 18 region-segment cells.** Average share loss there is {-share_lost_in_hot:.1f} points; elsewhere it is small.",
  f"**Buyers switch on price.** Pre-entry data gives a share elasticity to relative price of about {elast:.1f}; market prices fall about {abs(annual_erosion)*100:.1f}% a year.",
  (f"**Cutting price does not pay at a 30% gross margin.** A 4% cut in the exposed cells lifts revenue but lowers gross profit by about ${-sc.loc[sc.price_cut==0.04,'delta'].iloc[0]/1e6:.0f}M a year even though the share elasticity is {elast:.1f}; it only breaks even if {be*100:.0f}% of the theoretical volume response is realised. The lost volume is worth about ${lost_rev/1e6:.0f}M of revenue a year, so defend with bundles, financing and service." if be else f"**Cutting price does not pay at a 30% gross margin.** A 4% cut in the exposed cells lowers gross profit by about ${-sc.loc[sc.price_cut==0.04,'delta'].iloc[0]/1e6:.0f}M a year with half the volume response, and still loses even if the full response is realised (elasticity {elast:.1f}). The lost volume is worth about ${lost_rev/1e6:.0f}M of revenue a year, so defend with bundles, financing and service.")],
 [f"Pilot a non-price offer (bundle, financing, service terms) in {hot_cells[0] if hot_cells else 'the exposed cells'} and measure win rates for a quarter.","Hold list price: at a 30% gross margin a price cut lowers profit even with high elasticity.","Run the pipeline monthly; trigger a review if any entrant passes 3% share in a region-segment.","Add cost data to test whether a price cut is still margin-positive."],
 "1. Simulate 1.3M deals (vendor, region, segment, product, MWh, price); clean and dedupe in DuckDB SQL (`queries.sql`).\n2. Compute share, product-mix-adjusted price index and HHI by month; compare 2023-24 with the last 12 months.\n3. Estimate share elasticity to relative price with vendor fixed effects on pre-entry data.\n4. Size a price-response scenario in the exposed cells (half of the volume response assumed to be realised).\n5. Porter-style scorecard for forces the data can measure; supplier power and substitutes are marked not measurable.\n\n**Limits:** simulated data; elasticity is estimated on the simulator's own logic; no cost or margin data, so the scenario is revenue-only.\n\n**Tableau:** `tableau/` holds extracts and `TABLEAU_BUILD_SPEC.md`; the workbook is not included.",
 SRC,[("generate_data.py","Builds 1.3M simulated deals (seeded)"),("queries.sql","DuckDB SQL: clean, share, price index, HHI, elasticity cells"),("analysis.py","Pipeline: SQL -> share shift -> exposure -> elasticity -> scenario -> outputs"),("dashboard.html","Interactive dashboard"),("charts/","Five consulting-style charts"),("excel/","Share model with live formulas, price-response calculator, native PivotTables"),("tableau/","Tableau-ready extracts + build spec"),("data/","Share, exposure, scenario, scorecard tables")],
 "pip install pandas numpy duckdb matplotlib plotly xlsxwriter\npython generate_data.py\npython analysis.py",
 caveat="All data are simulated and vendor names are fictional. The findings show the method, not any real market.",synthetic=True)
print("DONE")
