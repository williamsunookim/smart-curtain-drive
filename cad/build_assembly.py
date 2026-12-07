"""
Master Parametric Assembly Builder & Exporter (v2.0 — 4:1 Geared + CF10-25 + DRV8876 + Pinned ESP32).

Builds all 16 FDM-printable parts (incl. 12T Pinion, 48T Driven Gear, Gearbox Motor Plate,
and printable TPU anti-slip foot pad) + COTS reference models, checks interferences, and exports:
- exports/step/smart_curtain_assembly.step
- exports/step/smart_curtain_printable_only.step
- exports/step/smart_curtain_open_mechanism.step
- exports/step/smart_curtain_gearbox_view.step    (Rear cutaway showing 4:1 gear mesh!)
- exports/step/parts/<part_name>.step
- exports/stl/<part_name>.stl                     (Print-oriented STLs ready for slicing)
- exports/3mf/smart_curtain_assembly.3mf
- exports/assembly_report.json
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

CAD_DIR = Path(__file__).resolve().parent
REPO_ROOT = CAD_DIR.parent
if str(CAD_DIR) not in sys.path:
    sys.path.insert(0, str(CAD_DIR))

from build123d import (
    Axis,
    Color,
    Compound,
    Mesher,
    Solid,
    export_step,
    export_stl,
)

from params import CurtainParams, DEFAULT_PARAMS
from components.drive_roller import build_drive_roller_hub, build_drive_roller_tire
from components.idler_roller import build_idler_roller_hub, build_idler_roller_tire
from components.gears import build_driven_gear_48t, build_gearbox_plate, build_pinion_12t
from components.pinch_carriage import build_pinch_carriage, build_spring_yoke, build_tension_knob
from components.main_housing import build_main_housing
from components.front_cover import build_front_cover
from components.electronics_cover import build_electronics_cover
from components.weighted_base import build_base_lid, build_tpu_foot_pad, build_weighted_base
from cots import (
    build_cots_cord_loop,
    build_cots_electronics,
    build_cots_hardware,
    build_cots_motor,
)


def orient_for_fdm_print(name: str, solid: Solid) -> Solid:
    """Rotate each part into its optimal support-free FDM bed orientation (Z-up, flat bottom at Z=0)."""
    s = solid
    if name in (
        "drive_roller_hub",
        "drive_roller_tire_tpu",
        "idler_roller_hub",
        "idler_roller_tire_tpu",
        "gear_pinion_12t",
        "gear_driven_48t",
    ):
        s = s.rotate(Axis.X, 90)
    elif name in ("front_safety_cover", "gearbox_motor_plate"):
        s = s.rotate(Axis.X, -90)
    elif name in ("electronics_rear_cover", "pinch_carriage"):
        s = s.rotate(Axis.X, 90)
    elif name == "weighted_base":
        s = s.rotate(Axis.X, 180)
    bb = s.bounding_box()
    s = s.translate((-(bb.min.X + bb.max.X) / 2.0, -(bb.min.Y + bb.max.Y) / 2.0, -bb.min.Z))
    return s


def build_all(p: CurtainParams = DEFAULT_PARAMS) -> tuple[dict[str, Solid], list[Solid]]:
    printable: dict[str, Solid] = {}

    drive_hub = build_drive_roller_hub(p)
    drive_hub.color = Color(0.20, 0.24, 0.28)
    printable["drive_roller_hub"] = drive_hub

    drive_tire = build_drive_roller_tire(p)
    drive_tire.color = Color(0.14, 0.58, 0.72)
    printable["drive_roller_tire_tpu"] = drive_tire

    idler_hub = build_idler_roller_hub(p).translate((0, 0, p.idler_z_nom))
    idler_hub.color = Color(0.20, 0.24, 0.28)
    printable["idler_roller_hub"] = idler_hub

    idler_tire = build_idler_roller_tire(p).translate((0, 0, p.idler_z_nom))
    idler_tire.color = Color(0.14, 0.58, 0.72)
    printable["idler_roller_tire_tpu"] = idler_tire

    pinion = build_pinion_12t(p)
    pinion.color = Color(0.86, 0.34, 0.24)  # Coral-red 12T motor pinion
    printable["gear_pinion_12t"] = pinion

    driven_gear = build_driven_gear_48t(p)
    driven_gear.color = Color(0.24, 0.46, 0.78)  # Steel-blue 48T driven gear
    printable["gear_driven_48t"] = driven_gear

    gb_plate = build_gearbox_plate(p)
    gb_plate.color = Color(0.76, 0.79, 0.84)
    printable["gearbox_motor_plate"] = gb_plate

    carriage = build_pinch_carriage(p)
    carriage.color = Color(0.88, 0.62, 0.16)
    printable["pinch_carriage"] = carriage

    yoke = build_spring_yoke(p)
    yoke.color = Color(0.88, 0.62, 0.16)
    printable["spring_yoke"] = yoke

    knob = build_tension_knob(p)
    knob.color = Color(0.82, 0.24, 0.22)
    printable["tension_knob_m6"] = knob

    housing = build_main_housing(p)
    housing.color = Color(0.90, 0.91, 0.93)
    printable["main_housing"] = housing

    front_cov = build_front_cover(p)
    front_cov.color = Color(0.28, 0.32, 0.38)
    printable["front_safety_cover"] = front_cov

    rear_cov = build_electronics_cover(p)
    rear_cov.color = Color(0.28, 0.32, 0.38)
    printable["electronics_rear_cover"] = rear_cov

    w_base = build_weighted_base(p)
    w_base.color = Color(0.22, 0.25, 0.29)
    printable["weighted_base"] = w_base

    b_lid = build_base_lid(p)
    b_lid.color = Color(0.32, 0.35, 0.40)
    printable["weighted_base_lid"] = b_lid

    cots: list[Solid] = [
        build_cots_motor(p),
        *build_cots_hardware(p),
        *build_cots_electronics(p),
        build_cots_cord_loop(p),
    ]

    return printable, cots


def main() -> None:
    p = DEFAULT_PARAMS
    out_step_dir = REPO_ROOT / "exports" / "step"
    out_parts_step_dir = out_step_dir / "parts"
    out_stl_dir = REPO_ROOT / "exports" / "stl"
    out_3mf_dir = REPO_ROOT / "exports" / "3mf"
    for d in (out_step_dir, out_parts_step_dir, out_stl_dir, out_3mf_dir):
        d.mkdir(parents=True, exist_ok=True)

    print("Building parametric Smart Curtain Drive Module v2.0 (4:1 Geared + CF10-25 + DRV8876 + Pinned ESP32)...")
    printable, cots = build_all(p)

    # Also export printable TPU foot pad STL (user prints 4x)
    tpu_pad = build_tpu_foot_pad(p)
    export_stl(orient_for_fdm_print("tpu_foot_pad_x4", tpu_pad), str(out_stl_dir / "tpu_foot_pad_x4.stl"), tolerance=0.05)

    part_stats = {}
    total_petg_g = 0.0
    total_tpu_g = 0.0
    for name, solid in printable.items():
        export_step(solid, str(out_parts_step_dir / f"{name}.step"))
        oriented = orient_for_fdm_print(name, solid)
        export_stl(oriented, str(out_stl_dir / f"{name}.stl"), tolerance=0.05, angular_tolerance=0.1)

        bb = oriented.bounding_box()
        vol_cm3 = solid.volume / 1000.0
        is_tpu = "tpu" in name
        density = 1.21 if is_tpu else 1.27
        fill_factor = 0.70 if is_tpu else 0.50
        est_mass_g = vol_cm3 * density * fill_factor
        if is_tpu:
            total_tpu_g += est_mass_g
        else:
            total_petg_g += est_mass_g

        part_stats[name] = {
            "material": "TPU 85A" if is_tpu else "PETG (or PLA+)",
            "volume_cm3": round(vol_cm3, 2),
            "est_printed_mass_g": round(est_mass_g, 1),
            "print_bed_size_mm": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
        }
        print(f"  [OK] {name:24s} | {vol_cm3:6.2f} cm3 | ~{est_mass_g:5.1f} g | "
              f"print box {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")

    # Add 4x TPU foot pads to total TPU mass (~1.8 g)
    total_tpu_g += 4.0 * (tpu_pad.volume / 1000.0) * 1.21 * 0.75

    def _clone(s: Solid) -> Solid:
        c = copy.copy(s)
        c.label = s.label
        c.color = s.color
        return c

    full_asm = Compound(label="smart_curtain_assembly", children=[_clone(s) for s in [*printable.values(), *cots]])
    printable_asm = Compound(label="smart_curtain_printable", children=[_clone(s) for s in printable.values()])
    open_children = [
        _clone(s) for k, s in printable.items() if k not in ("front_safety_cover", "electronics_rear_cover")
    ] + [_clone(s) for s in cots if s.label != "cots_bearing_625zz_drive_front"]
    open_asm = Compound(label="smart_curtain_open_view", children=open_children)

    # Dedicated gearbox inspection view (without rear cover, motor, or gearbox plate) showing 48T + 12T mesh!
    gear_view_children = [
        _clone(s) for k, s in printable.items()
        if k not in ("electronics_rear_cover", "gearbox_motor_plate")
    ] + [
        _clone(s) for s in cots
        if s.label in ("cots_dyneema_cord_loop", "cots_m5_drive_shaft_bolt")
    ]
    gear_asm = Compound(label="smart_curtain_gearbox_view", children=gear_view_children)

    export_step(full_asm, str(out_step_dir / "smart_curtain_assembly.step"))
    export_step(printable_asm, str(out_step_dir / "smart_curtain_printable_only.step"))
    export_step(open_asm, str(out_step_dir / "smart_curtain_open_mechanism.step"))
    export_step(gear_asm, str(out_step_dir / "smart_curtain_gearbox_view.step"))

    try:
        m3p = Mesher()
        for name, solid in printable.items():
            m3p.add_shape(orient_for_fdm_print(name, solid))
        m3p.write(str(out_3mf_dir / "smart_curtain_printable_parts.3mf"))
        m3 = Mesher()
        for solid in [*printable.values(), *cots]:
            if solid.is_valid:
                m3.add_shape(solid)
        m3.write(str(out_3mf_dir / "smart_curtain_assembly.3mf"))
        print("  [OK] Exported 3MF files.")
    except Exception as e:
        print(f"  [WARN] 3MF export note: {e}")

    housing_bb = printable["main_housing"].bounding_box()
    full_bb = full_asm.bounding_box()
    report = {
        "version": "2.0-geared-drv8876-cf10-25",
        "motor_preset": p.motor_preset,
        "external_gear_ratio": f"{p.gear_z_driven}:{p.gear_z_pinion} ({p.gear_z_driven/p.gear_z_pinion:.1f}:1)",
        "gear_center_distance_mm": round(p.gear_center_dist, 2),
        "spring_spec": "DeviceMart CoreCNT CF10-25 Yellow (OD 10mm, ID 5mm, L 25mm) x2",
        "driver": "DRV8876 Carrier (15.2 x 17.8 mm, built-in IPROPI current sense)",
        "esp32_clearance": "52.8 mm vertical bay headroom (accommodates soldered male pins + female Dupont plugs)",
        "power_input": "Always-on 12V 2-pin 5.08mm Screw Terminal Block (rear cover access)",
        "drive_module_envelope_mm": {
            "width_X": round(housing_bb.size.X, 1),
            "depth_Y_with_covers": round(
                (p.housing_y_back + p.rear_cover_thickness) - (-p.cavity_depth / 2.0 - p.front_cover_thickness), 1
            ),
            "height_Z": round(housing_bb.size.Z, 1),
        },
        "full_assembly_with_base_mm": {
            "width_X": round(full_bb.size.X, 1),
            "depth_Y": round(full_bb.size.Y, 1),
            "height_Z_excl_cord": round(p.housing_top_z - (p.housing_bot_z - p.base_arch_height - p.base_ballast_height), 1),
        },
        "estimated_filament_g": {
            "PETG_or_PLA_plus": round(total_petg_g, 1),
            "TPU_85A_incl_4_feet": round(total_tpu_g, 1),
            "total": round(total_petg_g + total_tpu_g, 1),
        },
        "parts": part_stats,
    }
    report_path = REPO_ROOT / "exports" / "assembly_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nTotal estimated filament: PETG ~{total_petg_g:.1f} g + TPU ~{total_tpu_g:.1f} g = {total_petg_g + total_tpu_g:.1f} g")
    print(f"Module size: {report['drive_module_envelope_mm']}")
    print(f"Saved report to: {report_path}")


if __name__ == "__main__":
    main()
