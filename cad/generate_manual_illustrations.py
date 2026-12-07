"""
Generate IKEA/Prusa-Style Step-by-Step Visual Assembly Sub-Assembly STEPs
for the Illustrated Korean Assembly Manual PDF.

Exports 6 dedicated semi-exploded sub-assembly STEPs into `exports/step/manual/`:
  - step1_nuts_knob.step        : Captive M6/M5 nuts & M6 tension knob press-fit
  - step2_rollers_orings.step   : O-rings & 625ZZ bearings exploded around rollers & covers
  - step3_gearbox_motor.step    : Motor (M3x6 front->back), 12T/48T gears, gearbox plate (M3x10 rear->front)
  - step4_pinch_guides.step     : Upper guides (M5x25 front->back), CF10-25 yellow springs, pinch carriage
  - step5_base_upward.step      : Weighted base upward M4x18 bolts from open ballast bay + base lid M4x10
  - step7_cord_cover_shaft.step : No-cut cord drop-in, front cover, M5x45 drive shaft + M4x16 front bolts
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path

CAD_DIR = Path(__file__).resolve().parent
REPO_ROOT = CAD_DIR.parent
if str(CAD_DIR) not in sys.path:
    sys.path.insert(0, str(CAD_DIR))

from build123d import Color, Compound, Solid, export_step

from params import DEFAULT_PARAMS
from build_assembly import build_all


def _c(s: Solid, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0) -> Solid:
    out = copy.copy(s)
    if dx or dy or dz:
        out = out.translate((dx, dy, dz))
    out.label = s.label
    out.color = s.color
    return out


def main() -> None:
    p = DEFAULT_PARAMS
    printable, cots = build_all(p)
    cb = {s.label: s for s in cots}

    out_dir = REPO_ROOT / "exports" / "step" / "manual"
    out_dir.mkdir(parents=True, exist_ok=True)

    # ---- STEP 1: Captive M6/M5 nuts & M6 Red Tension Knob ----
    s1 = Compound(label="step1_nuts_knob", children=[
        _c(printable["main_housing"]),
        _c(cb["cots_nut_m6_tension_captive"], 0, -18, 12),
        _c(cb["cots_nut_m5_guide_captive_1"], 0, 26, 0),
        _c(cb["cots_nut_m5_guide_captive_2"], 0, 26, 0),
        _c(printable["pinch_carriage"], 78, 0, 12),
        _c(cb["cots_nut_m5_idler_captive"], 78, 22, 12),
        _c(printable["tension_knob_m6"], 0, -24, -14),
        _c(cb["cots_bolt_m6x25_tension"], 0, -24, -32),
    ])
    export_step(s1, str(out_dir / "step1_nuts_knob.step"))

    # ---- STEP 2: O-Rings & 625ZZ Bearings on Drive Roller & Idler Roller ----
    s2 = Compound(label="step2_rollers_orings", children=[
        # Left group: Drive Roller + 2x Ø20 O-rings separated axially
        _c(printable["drive_roller_pla_cf"], -28, 0, 0),
        _c(cb["cots_oring_drive_20x3mm_1"], -28, -16, 0),
        _c(cb["cots_oring_drive_20x3mm_2"], -28, -28, 0),
        # Right group: Idler Roller + 2x 625ZZ bearings + 1x Ø18 O-ring
        _c(printable["idler_roller_pla_cf"], 28, 0, 26.7),
        _c(cb["cots_bearing_625zz_idler_1"], 28, -18, 26.7),
        _c(cb["cots_bearing_625zz_idler_2"], 28, 18, 26.7),
        _c(cb["cots_oring_idler_18x3mm"], 28, -32, 26.7),
    ])
    export_step(s2, str(out_dir / "step2_rollers_orings.step"))

    # ---- STEP 3: Motor (M3x6 front->back), 12T/48T Gears, Gearbox Plate (M3x10 rear->front) ----
    # Pull plate & motor cleanly outside rear bay so BOTH 48T/12T gears AND M3x6 / M3x10 bolt directions are 100% visible!
    s3_items = [
        _c(printable["main_housing"]),
        _c(printable["drive_roller_pla_cf"], 0, -22, 0),
        _c(printable["gear_driven_48t"], 0, 88, 0),
        _c(printable["gear_pinion_12t"], 0, 108, 0),
        _c(printable["gearbox_motor_plate"], 0, 128, 0),
        _c(cb["cots_bearing_625zz_drive_rear"], 0, 146, 0),
        _c(cb[f"cots_motor_{p.motor_preset}"], 0, 162, 0),
    ]
    for i in range(1, 7):
        # 6x M3x6 bolts enter from FRONT of gearbox_motor_plate into motor faceplate!
        s3_items.append(_c(cb[f"cots_bolt_m3x6_motor_{i}"], 0, 114, 0))
    for i in range(1, 5):
        # 4x M3x10 screws enter from REAR of gearbox_motor_plate forward into housing!
        s3_items.append(_c(cb[f"cots_bolt_m3x10_gearbox_plate_{i}"], 0, 158, 0))
    export_step(Compound(label="step3_gearbox_motor", children=s3_items), str(out_dir / "step3_gearbox_motor.step"))

    # ---- STEP 4: Upper Guides (M5x25 front->back), CF10-25 Springs, Pinch Carriage ----
    s4 = Compound(label="step4_pinch_guides", children=[
        _c(printable["main_housing"]),
        _c(printable["drive_roller_pla_cf"]),
        _c(cb["cots_oring_drive_20x3mm_1"]),
        _c(cb["cots_oring_drive_20x3mm_2"]),
        # Upper guide rollers & M5x25 bolts pulled out toward front (-Y)
        _c(cb["cots_guide_625zz_1"], 0, -18, 0),
        _c(cb["cots_guide_625zz_2"], 0, -18, 0),
        _c(cb["cots_bolt_m5x25_guide_1"], 0, -34, 0),
        _c(cb["cots_bolt_m5x25_guide_2"], 0, -34, 0),
        # Pinch carriage + idler + M5x25 pulled forward (-Y) & springs/yoke/knob pulled slightly down
        _c(printable["pinch_carriage"], 0, -36, 0),
        _c(printable["idler_roller_pla_cf"], 0, -36, 0),
        _c(cb["cots_oring_idler_18x3mm"], 0, -36, 0),
        _c(cb["cots_bolt_m5x25_idler_axle"], 0, -56, 0),
        _c(cb["cots_spring_cf10_25_yellow_1"], 0, -36, -20),
        _c(cb["cots_spring_cf10_25_yellow_2"], 0, -36, -20),
        _c(printable["spring_yoke"], 0, -36, -34),
        _c(printable["tension_knob_m6"], 0, 0, -24),
        _c(cb["cots_bolt_m6x25_tension"], 0, 0, -24),
    ])
    export_step(s4, str(out_dir / "step4_pinch_guides.step"))

    # ---- STEP 5: Weighted Base Upward M4x18 Bolts + Base Lid M4x10 ----
    s5_items = [
        _c(printable["main_housing"], 0, 0, 26),
        _c(printable["tension_knob_m6"], 0, 0, 26),
        _c(printable["weighted_base"], 0, 0, 0),
        _c(printable["weighted_base_lid"], 0, 0, -64),
    ]
    for i in range(1, 5):
        # 4x M4x18 bolts clearly visible below weighted_base shooting UP into main_housing!
        s5_items.append(_c(cb[f"cots_bolt_m4x18_base_upward_{i}"], 0, 0, -32))
        s5_items.append(_c(cb[f"cots_bolt_m4x10_base_lid_{i}"], 0, 0, -82))
    export_step(Compound(label="step5_base_upward", children=s5_items), str(out_dir / "step5_base_upward.step"))

    # ---- STEP 7: No-Cut Cord Drop-In + Front Cover + M5x45 Drive Bolt + M4x16 Cover Bolts ----
    s7_items = [
        _c(printable["main_housing"]),
        _c(printable["weighted_base"]),
        _c(printable["weighted_base_lid"]),
        _c(printable["drive_roller_pla_cf"]),
        _c(cb["cots_oring_drive_20x3mm_1"]),
        _c(cb["cots_oring_drive_20x3mm_2"]),
        _c(printable["idler_roller_pla_cf"]),
        _c(cb["cots_oring_idler_18x3mm"]),
        _c(printable["pinch_carriage"]),
        _c(printable["tension_knob_m6"]),
        _c(cb["cots_guide_625zz_1"]),
        _c(cb["cots_guide_625zz_2"]),
        _c(cb["cots_dyneema_cord_loop"], 0, -16, 10),
        _c(printable["front_safety_cover"], 0, -46, 0),
        _c(cb["cots_bearing_625zz_drive_front"], 0, -34, 0),
        _c(cb["cots_bolt_m5x45_drive_shaft"], 0, -66, 0),
        _c(cb["cots_nut_m5_drive_locknut"], 0, 76, 0),
    ]
    for i in range(1, 5):
        s7_items.append(_c(cb[f"cots_bolt_m4x16_front_cover_{i}"], 0, -68, 0))
    export_step(Compound(label="step7_cord_cover_shaft", children=s7_items), str(out_dir / "step7_cord_cover_shaft.step"))

    print("Exported all 6 semi-exploded manual STEPs to:", out_dir)


if __name__ == "__main__":
    main()
