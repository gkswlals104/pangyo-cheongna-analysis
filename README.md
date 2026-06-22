# 판교테크노밸리 vs 청라국제도시 — 업무지구 비교분석 시스템

핵심역 등시간권(isochrone)을 중심으로 두 업무지구의 **노동시장 접근성·토지이용**을 비교하는 정적 웹뷰어.
GitHub Pages 배포용 — 서버/DB 없이 동작한다.

## 구성
```
index.html                  뷰어 (Leaflet + Turf + Chart.js, CDN)
isochrone.py                등시간권 분석 엔진 (재현용)
build_sgis.py               SGIS 집계구 조인 + 도달 인구·종사자 산출
landuse_socio.py            토지이용·인구사회 지표 엔진
data/
  reachable_stations.geojson  도달역 + 도달시간/밴드  ← isochrone.py 출력
  isochrone_stats.json        통계패널용 요약(도달역·도달 인구·종사자)
  reachable_zones.geojson     60분 도달 집계구(인구·종사자) ← build_sgis.py 출력
  boundary.geojson            구역 경계 (※ 현재 임시. 지구단위계획 고시 경계로 교체)
  landuse_판교.geojson         (선택) 용도지역/건축물 — 넣으면 구역 비교 모드에서 자동 표출
  landuse_청라.geojson         (선택)
  landuse_socio_stats.json    (선택) landuse_socio.py 출력 → 구역 패널 자동 채움
```

## 두 가지 모드
- **등시간권** — 수도권 전역에 판교/청라 핵심역의 30/60분 도달권(폴리곤 + 도달역)을 겹쳐 표시. 슬라이더로 시간대 전환, 출발지 토글.
- **구역 비교** — 두 구역을 같은 축척으로 나란히. 경계 + (데이터 추가 시) 용도/건축물 choropleth, 필지 클릭 팝업.

## 로컬 미리보기
fetch는 `file://`에서 막히므로 로컬 서버로 띄운다:
```bash
cd site && python3 -m http.server 8000   # → http://localhost:8000
```

## GitHub Pages 배포
```bash
git init && git add . && git commit -m "viewer"
git branch -M main && git remote add origin <PUBLIC_REPO_URL> && git push -u origin main
# GitHub → Settings → Pages → Source: main / (root) → 저장
```
저장소는 **반드시 public** (아니면 시스템 평가 0점).

## 데이터 출처 · 기준
| 데이터 | 출처 | 기준 |
|---|---|---|
| 지하철 네트워크 | 수업 제공 subway_network.zip | export 2026-05-05, 운영망 필터 2026-06-22 |
| 인구·종사자(집계구) | SGIS 통계지리정보서비스 | 통계 2023년 / 경계 2025년 2분기, 서울·인천·성남분당 |
| 용도지역 | VWorld 토지이용계획정보 | (채울 것) |
| 건축물대장 | 건축HUB | (채울 것) |
| 도로망 | OpenStreetMap | (채울 것) |

SGIS는 인구(`to_in_001`)·종사자(`to_em_020`)를 집계구코드(`TOT_OA_CD`, 14자리)로 경계에 조인. `build_sgis.py` 참고.

## 재현 (등시간권)
```bash
pip install pandas numpy scipy shapely
python isochrone.py        # data/reachable_stations.geojson, isochrone_stats.json 갱신
```
SGIS 집계구 GeoJSON을 받으면 `isochrone.py` 상단 `ZONES_PATH`만 지정 → 도달 인구·종사자 합계와 `reachable_zones.geojson` 산출.

## 한계
등시간권 폴리곤은 도달역 convex hull 근사(실제 도보 도달권보다 넓게 잡힘). 보고서엔 도달역/도달 종사자 수치를 1차 근거로, 폴리곤은 시각적 보조로 사용할 것.

## AI 활용
코드 스캐폴딩·데이터 처리에 AI(Claude) 활용. 분석 해석·구역계 정의·수치 검증은 직접 수행.
