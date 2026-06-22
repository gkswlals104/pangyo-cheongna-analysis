#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SGIS 집계구 인구·종사자 조인 + 판교/청라 등시간권 도달 인구·종사자 산출."""
import os, json, unicodedata, numpy as np, pandas as pd, geopandas as gpd
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

SG="/home/claude/sgis"; NET="/home/claude/subway/subway_network/network"
T="2026-06-22"; WALK=1.1; CAP=1000
REGIONS={"11":"bnd_oa_11_2025_2Q","23":"bnd_oa_23_2025_2Q","31023":"bnd_oa_31023_2025_2Q"}
nfc=lambda s:unicodedata.normalize('NFC',s)

# ---- 1) SGIS 통계 로드 (헤더없음: 연도,집계구코드,항목,값) ----
csvdir=[d for d,_,_ in os.walk(SG) if 'reqdoc' in d][0]
files=os.listdir(csvdir)
def stat(prefix, kind):  # kind: '인구총괄' or '종사자수'
    fn=[f for f in files if nfc(f).startswith(prefix+'_') and kind in nfc(f)][0]
    df=pd.read_csv(os.path.join(csvdir,fn),header=None,dtype=str,encoding='utf-8-sig',
                   names=['yr','oa','item','val'])
    return df
def series(prefix, kind, item):
    df=stat(prefix,kind); df=df[df['item']==item]
    df['val']=pd.to_numeric(df['val'],errors='coerce')
    return df.set_index('oa')['val']

pop={}; wrk={}
for code in REGIONS:
    pop.update(series(code,'인구총괄','to_in_001').to_dict())
    wrk.update(series(code,'종사자수','to_em_020').to_dict())
print(f"인구 집계구 {len(pop)} · 종사자 집계구 {len(wrk)}")

# ---- 2) 경계 합치고 통계 조인 ----
gdfs=[gpd.read_file(f"{SG}/{d}/{d}.shp") for d in REGIONS.values()]
z=gpd.GeoDataFrame(pd.concat(gdfs,ignore_index=True),crs=gdfs[0].crs)  # EPSG:5179
z["tot_ppltn"]=z["TOT_OA_CD"].map(pop).fillna(0).astype(int)
z["tot_worker"]=z["TOT_OA_CD"].map(wrk).fillna(0).astype(int)
print(f"집계구 {len(z)}개 · 인구합 {z.tot_ppltn.sum():,} · 종사자합 {z.tot_worker.sum():,}")

# ---- 3) 지하철 그래프 + 판교/청라 도달시간 ----
n=pd.read_csv(f"{NET}/nodes.tsv",sep="\t"); l=pd.read_csv(f"{NET}/links.tsv",sep="\t")
eff=n["effective_begin"].fillna(""); eff=eff.where(eff!="",n["begin"])
act=set(n.loc[eff<=T,"id"]); n=n[n["id"].isin(act)].copy()
l=l[(l["begin"]<=T)&l["fromNode"].isin(act)&l["toNode"].isin(act)]
V=int(n["id"].max())+1
u,v=l["fromNode"].to_numpy(),l["toNode"].to_numpy()
A=csr_matrix((np.concatenate([l.timeFT,l.timeTF]),
   (np.concatenate([u,v]),np.concatenate([v,u]))),shape=(V,V))
sids=lambda pairs:[int(n[(n.statnm==a)&(n.linenm==b)].iloc[0].id) for a,b in pairs]
sol={"판교":dijkstra(A,indices=sids([("판교","신분당선"),("판교","경강선")]),min_only=True),
     "청라":dijkstra(A,indices=sids([("청라국제도시","공항철도")]),min_only=True)}

# ---- 4) 집계구 centroid → 최근접역(5179,KDTree) → 도달시간 → 합산 ----
st=n.copy(); coords=st[["x_5179","y_5179"]].to_numpy(); nid=st["id"].to_numpy()
tree=cKDTree(coords)
cen=z.geometry.centroid
dist,pos=tree.query(np.c_[cen.x,cen.y],k=1)
walk=dist/WALK; near_id=nid[pos]
z["near_dist"]=dist
res={}
for o in ("판교","청라"):
    zt=sol[o][near_id]+walk
    zt=np.where(dist<=CAP, zt, np.inf)
    z[f"reach_{o}"]=np.round(zt/60,1)
    res[o]={}
    for b in (30,60):
        m=zt<b*60
        res[o][f"{b}min"]={"pop":int(z.loc[m,"tot_ppltn"].sum()),
                            "worker":int(z.loc[m,"tot_worker"].sum())}

print("\n[등시간권 도달 인구·종사자]")
print(f"{'':10}{'30분 인구':>12}{'30분 종사자':>13}{'60분 인구':>12}{'60분 종사자':>13}")
for o in ("판교","청라"):
    r=res[o]
    print(f"{o:<10}{r['30min']['pop']:>12,}{r['30min']['worker']:>13,}{r['60min']['pop']:>12,}{r['60min']['worker']:>13,}")

# ---- 5) 저장 ----
out="/home/claude/site/data"
z4=z.to_crs(4326)
z4[["TOT_OA_CD","tot_ppltn","tot_worker","reach_판교","reach_청라","geometry"]]\
  .rename(columns={"TOT_OA_CD":"oa"}).to_file(f"{out}/sgis_zones.geojson",driver="GeoJSON")
# 통계 json 갱신
stj=json.load(open(f"{out}/isochrone_stats.json"))
for o in ("판교","청라"):
    stj["core"][o]["reach"]=res[o]
json.dump(stj,open(f"{out}/isochrone_stats.json","w"),ensure_ascii=False,indent=2)
print(f"\n→ {out}/sgis_zones.geojson  + isochrone_stats.json 갱신")
