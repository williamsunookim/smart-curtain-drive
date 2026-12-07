"""
Overlay IKEA / Prusa-style Korean directional bolt arrows & numbered callout badges
onto the 7 step-by-step sub-assembly CAD renders (`exports/renders/manual/step*_annotated.png`).
"""

from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
MANUAL_DIR = REPO_ROOT / "exports" / "renders" / "manual"
RENDERS_DIR = REPO_ROOT / "exports" / "renders"

FONT_BOLD = r"C:\Windows\Fonts\malgunbd.ttf"
FONT_REG = r"C:\Windows\Fonts\malgun.ttf"


def draw_arrow(
    draw: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    color: tuple[int, int, int] = (220, 38, 38),
    width: int = 8,
    head_len: int = 26,
    head_w: int = 16,
) -> None:
    x0, y0 = start
    x1, y1 = end
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1:
        return
    ux, uy = dx / L, dy / L
    # White outline for contrast on any background
    bx, by = x1 - ux * head_len, y1 - uy * head_len
    px, py = -uy, ux
    tri = [(x1, y1), (bx + px * head_w, by + py * head_w), (bx - px * head_w, by - py * head_w)]
    tri_out = [
        (x1 + ux * 3, y1 + uy * 3),
        (bx + px * (head_w + 4) - ux * 2, by + py * (head_w + 4) - uy * 2),
        (bx - px * (head_w + 4) - ux * 2, by - py * (head_w + 4) - uy * 2),
    ]
    draw.line([(x0, y0), (bx, by)], fill=(255, 255, 255), width=width + 6)
    draw.polygon(tri_out, fill=(255, 255, 255))
    draw.line([(x0, y0), (bx, by)], fill=color, width=width)
    draw.polygon(tri, fill=color)


def draw_callout(
    draw: ImageDraw.ImageDraw,
    pos: tuple[int, int],
    num: str,
    text: str,
    bg: tuple[int, int, int] = (15, 23, 42),
    badge_col: tuple[int, int, int] = (2, 132, 199),
    font_size: int = 28,
) -> None:
    font = ImageFont.truetype(FONT_BOLD, font_size)
    badge_font = ImageFont.truetype(FONT_BOLD, font_size)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 18, 12
    bw = 44
    x, y = pos
    w = bw + tw + pad_x * 2 + 8
    h = max(th + pad_y * 2, 50)
    # Shadow
    draw.rounded_rectangle([x + 4, y + 4, x + w + 4, y + h + 4], radius=12, fill=(0, 0, 0, 70))
    # Main pill
    draw.rounded_rectangle([x, y, x + w, y + h], radius=12, fill=bg, outline=(255, 255, 255), width=3)
    # Number circle
    cx, cy = x + 28, y + h // 2
    r = 18
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=badge_col)
    nb = draw.textbbox((0, 0), num, font=badge_font)
    draw.text((cx - (nb[2] - nb[0]) / 2, cy - (nb[3] - nb[1]) / 2 - 4), num, fill=(255, 255, 255), font=badge_font)
    # Label text
    draw.text((x + bw + 14, y + (h - th) // 2 - 4), text, fill=(255, 255, 255), font=font)


def draw_banner(draw: ImageDraw.ImageDraw, title: str, subtitle: str) -> None:
    font_t = ImageFont.truetype(FONT_BOLD, 34)
    font_s = ImageFont.truetype(FONT_REG, 24)
    draw.rounded_rectangle([24, 20, 1576, 108], radius=14, fill=(15, 23, 42))
    draw.text((48, 30), title, fill=(255, 255, 255), font=font_t)
    draw.text((48, 72), subtitle, fill=(148, 163, 184), font=font_s)


def annotate_step1() -> None:
    im = Image.open(MANUAL_DIR / "step1_raw.png").convert("RGBA")
    d = ImageDraw.Draw(im)
    draw_banner(d, "STEP 1. 매립 육각 너트 4개 & 빨간 M6 압착 노브 사전 조립", "너트를 먼저 포켓에 끼워 두면 나중 조립 시 한 손으로 볼트만 체결 가능!")
    # Arrows & callouts (1600x1200 coords measured from step1_raw.png)
    draw_arrow(d, (410, 1090), (425, 995), color=(220, 38, 38))
    draw_callout(d, (520, 990), "1", "M6×25 육각볼트 → 빨간 노브 바닥 홈에 ↑ 수직 압입", badge_col=(220, 38, 38))

    draw_arrow(d, (450, 750), (520, 765), color=(2, 132, 199))
    draw_callout(d, (40, 680), "2", "M6 너트 1개 → 하우징 바닥 육각 홈 안착", badge_col=(2, 132, 199))

    draw_arrow(d, (1120, 560), (1055, 615), color=(217, 119, 6))
    draw_callout(d, (1010, 440), "3", "M5 너트 1개 → 캐리지 뒤쪽 홈 삽입", badge_col=(217, 119, 6))

    draw_callout(d, (830, 170), "4", "M5 너트 2개 → 격벽 1 뒷면 홈 매립 (기어 전)", badge_col=(22, 163, 74))
    draw_arrow(d, (830, 200), (630, 305), color=(22, 163, 74))

    im.convert("RGB").save(MANUAL_DIR / "step1_annotated.png", quality=95)


def annotate_step2() -> None:
    im = Image.open(MANUAL_DIR / "step2_raw.png").convert("RGBA")
    d = ImageDraw.Draw(im)
    draw_banner(d, "STEP 2. 고무 O-링 (3개) & 625ZZ 베어링 (4개) 장착 방향", "TPU 불필요 — 시판 NBR/실리콘 O-링 3개로 3면 고무 V-밸리 압착 구현")
    # Drive roller O-rings (left group)
    draw_arrow(d, (215, 620), (355, 515), color=(2, 132, 199))
    draw_callout(d, (36, 150), "1", "구동 롤러: Ø20×3~3.5mm O-링 2개 장착", badge_col=(2, 132, 199))
    draw_callout(d, (36, 910), "팁", "두 O-링 사이 중앙 V-골에 커튼 줄이 안착됨 (육각 스템은 뒤쪽)", badge_col=(71, 85, 105))

    # Idler roller bearings + O-ring (right group)
    draw_arrow(d, (1125, 760), (1245, 660), color=(220, 38, 38))
    draw_arrow(d, (1430, 430), (1340, 495), color=(22, 163, 74))
    draw_arrow(d, (930, 740), (1055, 665), color=(22, 163, 74))
    draw_callout(d, (825, 150), "2", "아이들러: 625ZZ 2개 양쪽에서 압입 (→ ←)", badge_col=(22, 163, 74))
    draw_callout(d, (835, 960), "3", "아이들러 중앙 홈: Ø18×3~3.5mm O-링 1개", badge_col=(220, 38, 38))
    draw_callout(d, (36, 1060), "4", "전면 커버 중앙 & 기어박스 플레이트 후면에 나머지 625ZZ 2개도 미리 압입", badge_col=(124, 58, 237))

    im.convert("RGB").save(MANUAL_DIR / "step2_annotated.png", quality=95)


def annotate_step3() -> None:
    im = Image.open(MANUAL_DIR / "step3_raw.png").convert("RGBA")
    d = ImageDraw.Draw(im)
    draw_banner(d, "STEP 3. 4:1 외장 기어 & 모터 조립 (볼트 진입 방향 주의!)", "M3×6은 플레이트 앞→뒤(모터 고정) · M3×10은 뒤→앞(하우징 고정)")
    # 48T gear <- into housing
    draw_arrow(d, (775, 420), (685, 420), color=(37, 99, 235))
    draw_callout(d, (40, 150), "1", "48T 기어 → 구동 롤러 육각 스템 결합 (←)", badge_col=(37, 99, 235))

    # M3x6 bolts -> into motor from FRONT of plate!
    draw_arrow(d, (860, 520), (960, 520), color=(220, 38, 38))
    draw_callout(d, (640, 1010), "2", "M3×6 볼트 6개: 플레이트 앞→뒤로 모터 고정 (6mm 초과 금지!)", badge_col=(220, 38, 38))
    draw_arrow(d, (920, 995), (915, 625), color=(220, 38, 38))

    # 12T pinion onto motor D-shaft
    draw_callout(d, (40, 1010), "3", "12T 피니언: 모터 4mm D-축에 압입", badge_col=(234, 88, 12))
    draw_arrow(d, (555, 1005), (825, 595), color=(234, 88, 12))

    # M3x10 bolts <- from REAR of plate into housing!
    draw_arrow(d, (1245, 390), (1105, 390), color=(22, 163, 74))
    draw_arrow(d, (1215, 895), (1085, 895), color=(22, 163, 74))
    draw_callout(d, (960, 150), "4", "M3×10 ×4: 뒤→앞(←) 직선 체결", badge_col=(22, 163, 74))
    draw_callout(d, (1040, 740), "5", "625ZZ 후면 베어링 + ABHL 모터", badge_col=(71, 85, 105))

    im.convert("RGB").save(MANUAL_DIR / "step3_annotated.png", quality=95)


def annotate_step4() -> None:
    im = Image.open(MANUAL_DIR / "step4_raw.png").convert("RGBA")
    d = ImageDraw.Draw(im)
    draw_banner(d, "STEP 4. 상부 가이드(앞→뒤 한손 체결) & 노란 CF10-25 스프링 핀치 캐리지", "모든 전면 축 볼트(M5×25 ×3개)는 앞에서 뒤로(→) 매립 너트에 직결!")
    # Upper guide M5x25 bolts front -> back
    draw_arrow(d, (335, 330), (490, 290), color=(220, 38, 38))
    draw_arrow(d, (595, 360), (740, 320), color=(220, 38, 38))
    draw_callout(d, (40, 145), "1", "상부 가이드: 625ZZ ×2 + M5×25 앞→뒤(→) 매립 너트 체결", badge_col=(220, 38, 38))

    # Pinch idler M5x25 front -> back
    draw_arrow(d, (315, 795), (490, 740), color=(2, 132, 199))
    draw_callout(d, (40, 560), "2", "아이들러: M5×25 앞→뒤(→)", badge_col=(2, 132, 199))

    # Springs & Yoke & Knob
    draw_arrow(d, (640, 1070), (640, 960), color=(217, 119, 6))
    draw_callout(d, (880, 960), "3", "요크(Ø4.4 보스) + 노란 CF10-25 ×2 ↑ 삽입", badge_col=(217, 119, 6))
    draw_callout(d, (880, 1060), "4", "빨간 M6 노브: 하우징 바닥 아래에서 ↑ 3회전", badge_col=(22, 163, 74))

    im.convert("RGB").save(MANUAL_DIR / "step4_annotated.png", quality=95)


def annotate_step5() -> None:
    im = Image.open(MANUAL_DIR / "step5_raw.png").convert("RGBA")
    d = ImageDraw.Draw(im)
    draw_banner(d, "STEP 5. 무게추 베이스 상향 직선 체결 (아래→위 ↑) & 밸러스트 밀봉", "덮개를 닫기 전에 하단 개방 공간을 통해 M4×18 볼트 4개를 위로(↑) 먼저 체결!")
    # Upward M4x18 bolts from open ballast bay
    draw_arrow(d, (755, 860), (755, 690), color=(220, 38, 38))
    draw_callout(d, (40, 620), "1", "M4×18 ×4: 개방된 하단에서 위로(↑) 본체 체결", badge_col=(220, 38, 38))
    draw_arrow(d, (550, 665), (710, 725), color=(220, 38, 38))

    # Ballast & Lid M4x10 upward
    draw_arrow(d, (465, 1120), (465, 1005), color=(22, 163, 74))
    draw_arrow(d, (1135, 1100), (1135, 995), color=(22, 163, 74))
    draw_callout(d, (860, 1060), "2", "밸러스트 충전 후 덮개 M4×10 ×4 (↑) 체결", badge_col=(22, 163, 74))

    # 22 mm finger arch
    draw_callout(d, (925, 420), "3", "빨간 M6 노브: 22mm 아치 중앙 정렬", badge_col=(2, 132, 199))
    draw_arrow(d, (920, 455), (750, 505), color=(2, 132, 199))

    im.convert("RGB").save(MANUAL_DIR / "step5_annotated.png", quality=95)


def annotate_step6() -> None:
    im = Image.open(RENDERS_DIR / "dfma_wiring_and_bolts_rear.png").convert("RGBA")
    d = ImageDraw.Draw(im)
    draw_banner(d, "STEP 6. 후면 3D 배선 하네스 배치 & 후면 커버 체결 (뒤→앞 ←)", "선반(Z=+9mm) 하부 33mm 손가락 여유 공간 확보 · KF301 12V 나사 정면 노출")
    draw_callout(d, (40, 160), "1", "상단 선반: DRV8876(파랑) · Buck(청록) · KF301(초록)", badge_col=(2, 132, 199))
    draw_arrow(d, (780, 210), (885, 390), color=(2, 132, 199))

    draw_callout(d, (1010, 240), "2", "KF301 12V: 후면 창 직선 드라이버", badge_col=(22, 163, 74))
    draw_arrow(d, (1180, 305), (1055, 435), color=(22, 163, 74))

    draw_callout(d, (40, 960), "3", "하단 핀-업 ESP32 (USB-C 좌측 창 정렬, 위쪽 33mm 여유)", badge_col=(217, 119, 6))
    draw_arrow(d, (760, 955), (840, 770), color=(217, 119, 6))

    draw_callout(d, (1010, 960), "4", "후면 커버: M3×10 ×4 (뒤→앞 ←)", badge_col=(220, 38, 38))
    draw_arrow(d, (1160, 945), (1095, 795), color=(220, 38, 38))

    im.convert("RGB").save(MANUAL_DIR / "step6_annotated.png", quality=95)


def annotate_step7() -> None:
    im = Image.open(MANUAL_DIR / "step7_raw.png").convert("RGBA")
    d = ImageDraw.Draw(im)
    draw_banner(d, "STEP 7. 줄 무절단 210° 장착 · 전면 커버 · M5×45 주축 (앞→뒤 →)", "M5×45 주축은 앞에서 관통 후 뒤쪽에서 로크너트(Ø11.5mm 소켓 직선 진입) 체결")
    # Orange cord drop-in
    draw_arrow(d, (705, 135), (705, 225), color=(234, 88, 12))
    draw_callout(d, (830, 150), "1", "커튼 줄: 자르지 않고 상단 슬롯 ↓ 210° 감김", badge_col=(234, 88, 12))

    # M5x45 central drive shaft bolt front -> back
    draw_callout(d, (40, 540), "2", "M5×45 주축: 앞→뒤(→) 관통", badge_col=(220, 38, 38))
    draw_arrow(d, (380, 675), (535, 620), color=(220, 38, 38))

    # 4x M4x16 front cover bolts front -> back
    draw_arrow(d, (165, 455), (275, 425), color=(2, 132, 199))
    draw_arrow(d, (215, 895), (320, 845), color=(2, 132, 199))
    draw_callout(d, (40, 290), "3", "전면 커버: M4×16 ×4 (앞→뒤 →)", badge_col=(2, 132, 199))

    # Finger pinch on red M6 knob
    draw_callout(d, (920, 1020), "4", "장착 후 22mm 아치로 빨간 M6 노브 조임", badge_col=(22, 163, 74))
    draw_arrow(d, (915, 1045), (785, 860), color=(22, 163, 74))

    im.convert("RGB").save(MANUAL_DIR / "step7_annotated.png", quality=95)


def main() -> None:
    annotate_step1()
    annotate_step2()
    annotate_step3()
    annotate_step4()
    annotate_step5()
    annotate_step6()
    annotate_step7()
    print("Generated all 7 annotated Korean step illustrations in:", MANUAL_DIR)


if __name__ == "__main__":
    main()
