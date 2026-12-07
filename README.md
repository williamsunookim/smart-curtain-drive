# 범용 스마트 커튼 구동 모듈 (Universal Smart Curtain Drive Module)

기존 커튼 레일을 개조하거나 벽에 타공하지 않고, **커튼의 연속 고리형 저마찰 섬유 줄(다이니마/UHMWPE 등, 직경 1–5 mm)**을 절단 없이 장착해 스마트폰(Wi-Fi/BLE)으로 원격 정·역 개폐하는 **파라메트릭 FDM 3D 프린팅 기반 스마트 커튼 구동 장치**입니다.

| 전체 조립도 (안전 커버 장착) | 내부 핀치·캡스턴 기구부 (커버 개방) | 분해도 (Exploded View) |
|---|---|---|
| ![Assembly](exports/renders/assembly_iso.png) | ![Open Mechanism](exports/renders/open_mechanism_iso.png) | ![Exploded View](exports/renders/assembly_exploded.png) |

---

## 주요 설계 특징

- **저마찰 다이니마(UHMWPE) 대응 (1–5 mm 범용)**:
  - 상부 2개 **625ZZ 가이드 롤러**를 통한 **~210° 캡스턴 감김** + 6시 방향 **직동식 듀얼 스프링 핀치 롤러** 결합 구조.
  - 구동 롤러(Ø28 mm, **Shore 85A TPU 120° 얕은 V-크래들 + 24축방향 미세 리브**)와 크라운형 아이들러(Ø24 mm, 노즈 폭 5.2 mm < V-크래들 입구 5.8 mm)로 **1 mm 초극세 줄에서도 플랜지 충돌 없이** 5 mm 줄까지 균일 압착.
- **줄 무절단 3초 장착 & 완전 밀폐 안전 커버**:
  - 전면 안전 커버(`front_safety_cover`)의 M4 썸스크류만 풀면 전면이 완전 개방되어 고리형 줄을 자르지 않고 바로 장착 가능.
  - 커버를 닫으면 내부 **608ZZ 아웃보드 베어링**이 구동축을 양단 지지(Double-Shear)하고, 손가락 진입 방지 점검창(3.2 mm 슬롯)으로 회전부를 완전 보호.
- **벽 타공 없는 이중 고정 (바닥 거치 / 현수 무게추)**:
  - `124 × 96 mm` 광폭 저중심 베이스 + 실리콘 논슬립 패드(전도 안전율 6.5–9.2×) + 내부 충전식 밸러스트/3S 18650 배터리 수납부 + 현수 모드용 하단 보조 무게추 고리.
  - 하단 높이 18 mm 개방 아치로 바닥 거치 상태에서도 **단일 M6 널링 노브**를 돌려 핀치력(0–70 N) 즉시 미세 조절.
- **최소 구매·직접 납땜 전장 구성 (약 \$21 USD / 한화 ~3만 원)**:
  - **필수 전자 모듈 딱 4종**: **ESP32-DevKitC** + **DRV8871 드라이버** + **Mini-360/MP1584 5V Buck** + **JGA25-370 12V 77 RPM 홀 엔코더 감속 모터** *(확장보드·WAGO·외부 버튼·LED·INA219 생략 가능)*.
  - 외부 리미트 스위치나 전류 센서 없이도 **홀 엔코더 스톨 감지(`220 ms` 무회전 차단 + `6 mm` 역방향 장력 해제)**와 DRV8871 하드웨어 전류 제한(`R_LIM` 저항 1개 교체)으로 레일·줄 손상 방지 *(정밀 mA 계측 원할 시 INA219 선택 장착 가능)*.
- **100% 파라메트릭 CAD (`build123d`)**:
  - 실제 커튼 줄 직경과 당김력을 측정한 뒤 [`cad/params.py`](cad/params.py)만 수정하면 모든 STEP, 인쇄용 STL(12종), 3MF 파일 자동 재생성.

---

## 주요 사양 요약

| 항목 | 설계 사양 |
|---|---|
| 대응 줄 직경 / 재질 | **1.0 – 5.0 mm** (다이니마/UHMWPE, 폴리에스터, 블라인드 비드/섬유 줄) |
| 구동 모듈 크기 / 베이스 포함 | `86 × 98 × 98 mm` / `124 × 96 × 144 mm` |
| 기본 모터 / 속도 / 연속 견인력 | JGA25-370 12V 77 RPM + 홀 엔코더 / **111 mm/s** (2.5m 약 22.5초) / **29.7 N** |
| 핀치력 조절 범위 | **0 – 73 N** (SUS304 병렬 압축 스프링 2개, 단일 M6 노브) |
| 전원 방식 | **12V 2A DC 유선 어댑터** 또는 **3S 11.1V 18650 배터리 팩** (베이스 내장 가능) |
| 3D 프린팅 필라멘트 | PETG ~311 g + Shore 85A TPU ~3.2 g (**총 ~314 g**, 180×180 mm 베드 호환) |
| 예상 필수 구매 비용 | 약 **\$21 USD** *(ESP32·12V 어댑터 보유 시 **약 \$16.50**)* |

---

## 저장소 구조

```text
├── calc/
│   ├── curtain_physics.py            # 다이니마 마찰, 핀치력, 토크, 모터, 안정성 계산기
│   └── calc_summary.json             # 수치 해석 결과 JSON
├── cad/
│   ├── params.py                     # 단일 진실 원천(SSOT) 파라메트릭 치수 설정
│   ├── components/                   # 12개 FDM 출력 부품 build123d 모듈
│   ├── cots.py                       # 기성품(모터/베어링/스프링/전장/줄) 참조 모델
│   └── build_assembly.py             # 전체 어셈블리 빌드, 간섭 검증, STEP/STL/3MF 일괄 출력
├── exports/
│   ├── step/                         # 전체/개별 STEP 파일
│   ├── stl/                          # FDM 최적 인쇄 자세로 정렬된 12개 STL 파일
│   ├── 3mf/                          # 멀티파트 3MF 파일
│   └── renders/                      # 정면, 등각, 분해, 후면 전장 렌더링 이미지
├── firmware/
│   └── esp32_curtain_controller/     # Wi-Fi 웹 UI, 엔코더 위치 제어, INA219 과부하 차단 펌웨어
└── docs/
    ├── DESIGN_REPORT.md              # 종합 기구·토크·핀치력·안정성 설계 보고서
    ├── BOM.md                        # 상세 부품 목록(BOM) 및 권장 규격
    ├── WIRING_DIAGRAM.md             # 전자 모듈 배선도 및 핀맵 가이드
    ├── wiring_diagram.svg            # 고해상도 벡터 배선도
    └── ASSEMBLY_AND_MAINTENANCE.md   # 3D 프린팅, 조립, 줄 장착, 보정 및 유지보수 매뉴얼
```

---

## 문서 바로가기

1. [종합 설계 보고서 (기구·토크·핀치력·안정성 계산)](docs/DESIGN_REPORT.md)
2. [부품 목록 (BOM) 및 권장 규격](docs/BOM.md)
3. [전자 모듈 배선도 및 핀맵](docs/WIRING_DIAGRAM.md) ([SVG 원본](docs/wiring_diagram.svg))
4. [3D 프린팅, 조립 및 유지보수 매뉴얼](docs/ASSEMBLY_AND_MAINTENANCE.md)
5. [ESP32 펌웨어 및 스마트폰 웹 UI 가이드](firmware/esp32_curtain_controller/README.md)

---

## 파라메트릭 재생성 방법 (실측 후 치수 반영)

```powershell
# 1. cad/params.py 에서 cord_dia_nom, motor_preset("JGA25-370" / "JGB37-520") 등 수정
# 2. 물리 계산 및 전체 CAD (STEP / STL / 3MF) 일괄 재생성
cad run calc/curtain_physics.py
cad run cad/build_assembly.py
```
