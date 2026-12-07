# 범용 스마트 커튼 구동 모듈 v2.0 (Universal Smart Curtain Drive Module)

기존 커튼 레일을 개조하거나 벽에 타공하지 않고, **커튼의 연속 고리형 저마찰 섬유 줄(다이니마/UHMWPE 등, 직경 1–5 mm)**을 절단 없이 장착해 스마트폰(Wi-Fi/BLE)으로 원격 정·역 개폐하는 **파라메트릭 FDM 3D 프린팅 기반 스마트 커튼 구동 장치**입니다.

| 전체 조립도 (안전 커버 장착) | 내부 핀치 기구부 (커버 개방) | 4:1 외장 기어 감속단 (`12T ↔ 48T`) | 후면 전장 베이 (`DRV8876` + 핀 장착 `ESP32` + `12V 터미널`) |
|---|---|---|---|
| ![Assembly](exports/renders/assembly_iso.png) | ![Open Mechanism](exports/renders/open_mechanism_iso.png) | ![Gearbox Mesh](exports/renders/gearbox_mesh_rear.png) | ![Rear Bay](exports/renders/rear_electronics_iso.png) |

---

## v2.0 주요 설계 특징 (실전 부품 맞춤 최적화)

- **보유 모터 100% 재활용 (`CHR-GM25-370-ABHL 12V 350 RPM` + 4:1 외장 기어 감속단)**:
  - 모듈 `1.0`, 인볼류트 `12T 피니언 → 48T 기어` **4.0:1 외장 감속단**을 밀폐 기어박스 베이(`Y = +15.8..+24.8`)에 내장해 고속 저토크 모터(`350 RPM`)를 **`87.5 RPM`, 연속 당김력 `24.1 N` (2.5 m 커튼 약 `19.8초`)**으로 완벽 변환.
  - 모터 4 mm D-축 토크가 1/4(`~0.10 N·m`)로 줄어 **황동 커플러 불필요**, 구동 롤러는 전용 **M5 축 + 625ZZ 베어링 2개**로 지지되어 모터 축 수명 극대화.
  - 전체 베어링을 **625ZZ (5×16×5 mm) 단일 규격 6개**로 통일 (608ZZ 불필요).
- **100% `PLA-CF` + `PLA Matte` 출력 (TPU·PETG 불필요!) + 시판 고무 O-링 롤러**:
  - TPU 타이어 대신 **PLA-CF 일체형 홈 풀리 + 시판 고무/실리콘 O-링 3개**(구동용 Ø20×3~3.5 mm × 2개 + 아이들러용 Ø18×3~3.5 mm × 1개)로 **3면 고무 V-밸리 압착**을 구현 (저마찰 다이니마 그립력 오히려 향상!).
  - 하중·기어·스프링 부위는 강성/내크리프가 우수한 **PLA-CF**, 외장 커버·베이스는 태양열을 반사하는 밝은 색 **PLA Matte**로 배정.
- **디바이스마트 `CF10-25` 노란 금형 스프링 × 2개 + 1–5 mm 저마찰 다이니마 대응**:
  - [코아씨앤티 CF10-25](https://www.devicemart.co.kr/goods/view?no=15289318) (외경 10 / 내경 5 / 길이 25 mm, 병렬 $k_{\text{eff}} \approx 7.4\text{ N/mm}$) 맞춤 Ø4.4 mm 요크 보스 적용.
  - 상부 가이드 롤러를 통한 **~210° 캡스턴 랩** + 6시 방향 **직동식 O-링 핀치 롤러**로 1–5 mm 다이니마 줄을 슬립·플랜지 충돌 없이 구동.
- **`DRV8876` 내장 전류 센싱(`IPROPI`) + 12V 상시 터미널 블럭 + 핀 장착 `ESP32` 전용 패키징**:
  - **DRV8876**의 아날로그 전류 출력(`IPROPI` → ESP32 `GPIO34`)을 활용해 **별도 INA219 센서 없이** 3중 과부하 차단(`IPROPI` + 홀 엔코더 스톨 + `nFAULT`)과 6 mm 역방향 장력 해제 구현.
  - **핀 헤더가 이미 납땜된 ESP32-DevKitC** + 암 듀폰 플러그까지 여유롭게 들어가는 **높이 `52.8 mm` 광폭 하단 전장 베이**와 좌측 USB-C 창 확보.
  - 후면 커버 상단 좌측 개구부에 **2핀 5.08 mm 12V 상시 스크류 터미널 블럭(KF301)** 직결 배치.
- **CalculiX 3D FEM 구조 검증 & 전 부품 안전 필렛 (v2.2)**:
  - Netgen 2차 `C3D10` 요소 + CalculiX로 핵심 `PLA-CF` 5개 부품(`gear_pinion_12t`, `drive_roller_pla_cf`, `pinch_carriage`, `gear_driven_48t`, `main_housing`) 최악 하중(`70 N` 핀치 / `0.66 N·m` 스톨) 검증 완료 — **최대 변위 `< 0.06 mm`, 전 부품 최소 안전율 2.74× (최약 Z축) / 4.93× (XY) 이상 PASS** ([FEM 요약 이미지](fea/fem_stress_summary.png)).
  - 외곽 `R5.0 mm`, 바닥 베이스 `R6.0 mm`, 전면 커버 `R2.2 mm`, 손가락 아치 `R2.5 mm`, 줄 인입구 `R1.6 mm`, M6 노브 `1.2 mm` 모따기 적용으로 날카로운 모서리 제거.
- **줄 무절단 3초 장착 & 벽 타공 없는 이중 고정**:
  - 전면 안전 커버(`front_safety_cover`) 개방 시 줄 절단 없이 바로 장착, 폭 3.2 mm 손가락 진입 방지 점검창 적용.
  - 광폭 무게추 베이스(`132 × 114 mm`, 전도 안전율 `7.1–10.1×`) + TPU 출력 논슬립 패드 4개 + 하단 18 mm 개방 아치(단일 M6 노브 조절).

---

## 주요 사양 요약 (v2.0)

| 항목 | 설계 사양 |
|---|---|
| 대응 줄 직경 / 재질 | **1.0 – 5.0 mm** (다이니마/UHMWPE, 폴리에스터, 섬유 줄) |
| 구동 모듈 크기 / 베이스 포함 | `94.0 × 113.5 × 98.0 mm` / `132.0 × 114.0 × 144.0 mm` |
| 모터 + 외장 감속단 | `CHR-GM25-370-ABHL (12V 350 RPM)` + **4:1 인볼류트 스퍼 기어 (`12T→48T`)** → `87.5 RPM`, 연속 **24.1 N** (최대 113 N) |
| 드라이버 / 과부하 보호 | **DRV8876** (`PH/EN`, `nSLEEP`, `nFAULT`, 내장 `IPROPI` ADC) + 홀 엔코더 스톨 감지 |
| 핀치 스프링 | **2× [코아씨앤티] CF10-25 노란색 금형 스프링** (Ø10 × 내경 5 × 길이 25 mm, 병렬 최대 ~70 N) |
| 전원 입력 | 후면 **12V 2핀 5.08 mm 상시 터미널 블럭** (12V 2A 어댑터 또는 3S 18650 배터리) |
| 3D 프린팅 필라멘트 | **`PLA_CF_*.stl` 7종 (~43 g) + `PLA_Matte_*.stl` 6종 (~304 g)** (**총 ~347 g**, 파일명에 소재 명시) |

---

## 문서 바로가기

1. **[상세 조립·배선·보정 설명서 PDF (A4 8페이지, 인쇄용)](docs/Smart_Curtain_Assembly_Manual.pdf)**
2. [부품 목록 (BOM) — v2.1 PLA-CF / PLA Matte 전용](docs/BOM.md)
3. [전자 배선도 & 핀맵 (`DRV8876` + `12V 터미널`)](docs/WIRING_DIAGRAM.md) ([SVG 원본](docs/wiring_diagram.svg))
4. [종합 설계 보고서 (기구·토크·핀치력·FEM 검증)](docs/DESIGN_REPORT.md)
5. [3D 프린팅, 조립 및 유지보수 매뉴얼 (Markdown)](docs/ASSEMBLY_AND_MAINTENANCE.md)
6. [ESP32 `DRV8876` 펌웨어 소스](firmware/esp32_curtain_controller/esp32_curtain_controller.ino)

---

## 파라메트릭 재생성 방법

```powershell
# cad/params.py 수정 후 일괄 재생성 (STEP / STL / 3MF)
cad run calc/curtain_physics.py
cad run cad/build_assembly.py
```
