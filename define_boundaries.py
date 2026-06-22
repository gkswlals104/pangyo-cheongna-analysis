#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""구역계 정의 + 면적 + 직주비(§3-3) 산출.
집계구-구역 불일치는 '집계구 중심점 포함 기준'으로 처리(§3-3 공간단위 통합)."""
import os, json, unicodedata, pandas as pd, geopandas as gpd
from shapely.geometry import shape, Polygon

SG="/home/claude/sgis"; OUT="/home/claude/site/data"
REGIONS={"11":"bnd_oa_11_2025_2Q","23":"bnd_oa_23_2025_2Q","31023":"bnd_oa_31023_2025_2Q"}
nfc=lambda s:unicodedata.normalize('NFC',s)

# ── 구역계 정의 (지구단위계획구역 근사. 보고서에서 고시 경계로 검증·인용할 것) ──
BOUNDARY={
 "판교": {"name":"판교테크노밸리(제1판교) 자족·업무용지 일대 [분석용 근사경계]",
   "coords":[[127.1020,37.3990],[127.1165,37.3990],[127.1165,37.4095],[127.1020,37.4095]]},
 "청라": {"name":"청라국제도시 업무·상업 핵심부 [분석용 근사경계]",
   "coords":[[126.6395,37.5285],[126.6585,37.5285],[126.6585,37.5400],[126.6395,37.5400]]},
}

# ── SGIS 집계구 pop/worker 조인 (build_sgis 로직 재사용) ──
csvdir=[d for d,_,_ in os.walk(SG) if 'reqdoc' in d][0]; files=os.listdir(csvdir)
def series(prefix,kind,item):
    fn=[f for f in files if nfc(f).startswith(prefix+'_') and kind in nfc(f)][0]
    df=pd.read_csv(os.path.join(csvdir,fn),header=None,dtype=str,encoding='utf-8-sig',
                   names=['yr','oa','item','val']); df=df[df['item']==item]
    df['val']=pd.to_numeric(df['val'],errors='coerce'); return df.set_index('oa')['val']
pop={};wrk={}
for c in REGIONS: pop.update(series(c,'인구총괄','to_in_001').to_dict()); wrk.update(series(c,'종사자수','to_em_020').to_dict())
z=gpd.GeoDataFrame(pd.concat([gpd.read_file(f"{SG}/{d}/{d}.shp") for d in REGIONS.values()],ignore_index=True),crs=5179)
z["pop"]=z["TOT_OA_CD"].map(pop).fillna(0).astype(int)
z["wrk"]=z["TOT_OA_CD"].map(wrk).fillna(0).astype(int)
z["cen"]=z.geometry.centroid

# ── 구역별 면적·직주비 ──
feats=[]; stats={}
for reg,info in BOUNDARY.items():
    poly=gpd.GeoSeries([Polygon(info["coords"])],crs=4326).to_crs(5179).iloc[0]
    area_km2=round(poly.area/1e6,3)
    inside=z[z["cen"].within(poly)]
    p=int(inside["pop"].sum()); w=int(inside["wrk"].sum())
    jhr=round(w/p,3) if p else None
    stats[reg]={"region":reg,"region_area_km2":area_km2,"oa_count":int(len(inside)),
                "resident_pop":p,"workers":w,"job_housing_ratio":jhr}
    ring=list(info["coords"])
    if ring[0]!=ring[-1]: ring=ring+[ring[0]]
    feats.append({"type":"Feature",
        "properties":{"region":reg,"name":info["name"],"area_km2":area_km2,"placeholder":False},
        "geometry":{"type":"Polygon","coordinates":[ring]}})
    print(f"[{reg}] 면적 {area_km2} km² · 집계구 {len(inside)}개 · 상주인구 {p:,} · 종사자 {w:,} · 직주비 {jhr}")

# ── 저장: boundary.geojson + landuse_socio_stats.json(직주비 부분) ──
json.dump({"type":"FeatureCollection",
   "note":"분석용 근사경계. 집계구 중심점 포함 기준으로 통계 집계.","features":feats},
   open(f"{OUT}/boundary.geojson","w"),ensure_ascii=False,indent=2)
ls_path=f"{OUT}/landuse_socio_stats.json"
ls=json.load(open(ls_path)) if os.path.exists(ls_path) else {}
for reg in BOUNDARY:
    ls.setdefault(reg,{}).update({"region":reg,
        "job_housing_ratio":stats[reg]["job_housing_ratio"],
        "resident_pop":stats[reg]["resident_pop"],"workers":stats[reg]["workers"],
        "region_area_km2":stats[reg]["region_area_km2"]})
json.dump(ls,open(ls_path,"w"),ensure_ascii=False,indent=2)
print(f"\n→ {OUT}/boundary.geojson  ·  landuse_socio_stats.json (직주비 갱신)")
