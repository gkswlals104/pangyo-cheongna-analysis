import os, json, math
import geopandas as gpd, pandas as pd
OUT='/home/claude/site/data'
def entropy(shares):
    ps=[s for s in shares if s>0]; N=len(ps)
    return 0.0 if N<=1 else round(-sum(p*math.log(p) for p in ps)/math.log(N),3)
res={}
feats=[]
for reg in ['판교','청라']:
    g=gpd.read_file(f'/home/claude/bld/clip_{reg}.gpkg')
    g['use']=g['A9']; g['gfa']=pd.to_numeric(g['A14'],errors='coerce')
    g['site']=pd.to_numeric(g['A15'],errors='coerce'); g['pnu']=g['A2'].astype(str)
    b=g[g['gfa']>0].copy()
    tot=b['gfa'].sum()
    mix={k:round(v/tot,4) for k,v in b.groupby('use')['gfa'].sum().sort_values(ascending=False).items()}
    site=b.drop_duplicates('pnu')['site'].sum()
    far=round(tot/site,3) if site else None
    res[reg]={'building_use_mix':mix,'LUM':entropy(mix.values()),
              'FAR_mean':far,'gfa_sum':int(tot),'building_count':int(len(b))}
    print(f'[{reg}] 동 {len(b)} · 연면적 {int(tot):,}㎡ · LUM {res[reg]["LUM"]} · 용적률 {far} · 업무 {mix.get("업무시설",0)*100:.1f}%')
    print('   주용도:', {k:f"{v*100:.0f}%" for k,v in list(mix.items())[:5]})
    # 건물 레이어(4326, 간소화)
    gg=g.to_crs(5186); gg['geometry']=gg.simplify(1); gg=gg.to_crs(4326)
    for _,r in gg.iterrows():
        if r.geometry is None or r.geometry.is_empty: continue
        feats.append({'type':'Feature','properties':{
            'region':reg,'use':(r['use'] if pd.notna(r['use']) else '미상'),
            'gfa':None if pd.isna(r['gfa']) else round(float(r['gfa']))},
            'geometry':r.geometry.__geo_interface__})
# landuse_socio_stats.json 갱신(직주비 등 기존 값 보존)
p=f'{OUT}/landuse_socio_stats.json'; ls=json.load(open(p))
for reg in ['판교','청라']:
    ls.setdefault(reg,{}).update(res[reg])
json.dump(ls,open(p,'w'),ensure_ascii=False,indent=2)
# 건물 레이어 저장 (구역별 합치되 viewer가 region으로 필터)
for reg in ['판교','청라']:
    rf=[f for f in feats if f['properties']['region']==reg]
    json.dump({'type':'FeatureCollection','features':rf},
              open(f'{OUT}/landuse_{reg}.geojson','w'),ensure_ascii=False)
    print(f'→ landuse_{reg}.geojson ({len(rf)} 동)')
print('→ landuse_socio_stats.json 갱신')
