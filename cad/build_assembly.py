"""
Master Parametric Assembly Builder & Exporter (v2.1 — 100% PLA-CF / PLA Matte + Rubber O-Rings, ZERO TPU/PETG!).

Builds all 13 rigid FDM-printable parts (all in PLA-CF or PLA Matte — zero TPU or PETG required!)
+ COTS reference models (CHR-GM25-370-ABHL, CF10-25 yellow die springs, DRV8876, pinned ESP32,
12V 2-pin terminal block, 6x 625ZZ bearings, 3x standard rubber O-rings, Dyneema cord loop).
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
from components.drive_roller import build_drive_roller_pla_cf
from components.idler_roller import build_idler_roller_pla_cf
from components.gears import build_driven_gear_48t, build_gearbox_plate, build_pinion_12t
from components.pinch_carriage import build_pinch_carriage, build_spring_yoke, build_tension_knob
from components.main_housing import build_main_housing
from components.front_cover import build_front_cover
from components.electronics_cover import build_electronics_cover
from components.weighted_base import build_base_lid, build_weighted_base
from cots import (
    build_cots_cord_loop,
    build_cots_electronics,
    build_cots_hardware,
    build_cots_motor,
    build_cots_wiring,
)

# Material assignment (FEM-verified):
# - PLA-CF (7 internal drivetrain/gear/constant-spring-load parts, ~43 g total!)
# - PLA Matte (6 outer housing/cover/base/knob parts, ~330 g — main_housing FEM verified @ 1.23 MPa -> 14.6x SF!)
PLA_CF_PARTS = {
    "drive_roller_pla_cf",
    "idler_roller_pla_cf",
    "gear_pinion_12t",
    "gear_driven_48t",
    "gearbox_motor_plate",
    "pinch_carriage",
    "spring_yoke",
}

STL_FILENAMES = {
    "gear_pinion_12t": "PLA_CF_gear_pinion_12t.stl",
    "gear_driven_48t": "PLA_CF_gear_driven_48t.stl",
    "drive_roller_pla_cf": "PLA_CF_drive_roller.stl",
    "idler_roller_pla_cf": "PLA_CF_idler_roller.stl",
    "pinch_carriage": "PLA_CF_pinch_carriage.stl",
    "spring_yoke": "PLA_CF_spring_yoke.stl",
    "gearbox_motor_plate": "PLA_CF_gearbox_motor_plate.stl",
    "main_housing": "PLA_Matte_main_housing.stl",
    "front_safety_cover": "PLA_Matte_front_safety_cover.stl",
    "electronics_rear_cover": "PLA_Matte_electronics_rear_cover.stl",
    "weighted_base": "PLA_Matte_weighted_base.stl",
    "weighted_base_lid": "PLA_Matte_weighted_base_lid.stl",
    "tension_knob_m6": "PLA_Matte_tension_knob_m6.stl",
}


def orient_for_fdm_print(name: str, solid: Solid) -> Solid:
    """Rotate each part into its optimal support-free FDM bed orientation (Z-up, flat bottom at Z=0)."""
    s = solid
    if name in (
        "drive_roller_pla_cf",
        "idler_roller_pla_cf",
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

    drive_roller = build_drive_roller_pla_cf(p)
    drive_roller.color = Color(0.20, 0.22, 0.25)  # Matte carbon-black PLA-CF
    printable["drive_roller_pla_cf"] = drive_roller

    idler_roller = build_idler_roller_pla_cf(p).translate((0, 0, p.idler_z_nom))
    idler_roller.color = Color(0.20, 0.22, 0.25)
    printable["idler_roller_pla_cf"] = idler_roller

    pinion = build_pinion_12t(p)
    pinion.color = Color(0.86, 0.34, 0.24)
    printable["gear_pinion_12t"] = pinion

    driven_gear = build_driven_gear_48t(p)
    driven_gear.color = Color(0.24, 0.46, 0.78)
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
    housing.color = Color(0.90, 0.91, 0.93)  # Light PLA Matte/CF reflects sunlight near window!
    printable["main_housing"] = housing

    front_cov = build_front_cover(p)
    front_cov.color = Color(0.82, 0.84, 0.87)  # Light matte gray PLA Matte (low solar heat gain!)
    printable["front_safety_cover"] = front_cov

    rear_cov = build_electronics_cover(p)
    rear_cov.color = Color(0.82, 0.84, 0.87)
    printable["electronics_rear_cover"] = rear_cov

    w_base = build_weighted_base(p)
    w_base.color = Color(0.32, 0.35, 0.40)
    printable["weighted_base"] = w_base

    b_lid = build_base_lid(p)
    b_lid.color = Color(0.36, 0.39, 0.44)
    printable["weighted_base_lid"] = b_lid

    cots: list[Solid] = [
        build_cots_motor(p),
        *build_cots_hardware(p),
        *build_cots_electronics(p),
        *build_cots_wiring(p),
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

    # Clean existing STLs so exports/stl/ contains ONLY the clearly material-prefixed PLA_CF_* / PLA_Matte_* STLs
    for old_stl in out_stl_dir.glob("*.stl"):
        old_stl.unlink()

    print("Building parametric Smart Curtain Drive Module v2.2 (Material-prefixed PLA_CF_ / PLA_Matte_ STLs)...")
    printable, cots = build_all(p)

    part_stats = {}
    total_pla_cf_g = 0.0
    total_pla_matte_g = 0.0
    for name, solid in printable.items():
        export_step(solid, str(out_parts_step_dir / f"{name}.step"))
        oriented = orient_for_fdm_print(name, solid)
        stl_name = STL_FILENAMES[name]
        export_stl(oriented, str(out_stl_dir / stl_name), tolerance=0.05, angular_tolerance=0.1)

        bb = oriented.bounding_box()
        vol_cm3 = solid.volume / 1000.0
        is_cf = name in PLA_CF_PARTS
        density = 1.29 if is_cf else 1.24
        fill_factor = 0.55 if is_cf else 0.45
        est_mass_g = vol_cm3 * density * fill_factor
        if is_cf:
            total_pla_cf_g += est_mass_g
        else:
            total_pla_matte_g += est_mass_g

        part_stats[stl_name] = {
            "part_id": name,
            "material": "PLA-CF (Required: gear/torque/spring-creep)" if is_cf else "PLA Matte (FEM-verified safe)",
            "volume_cm3": round(vol_cm3, 2),
            "est_printed_mass_g": round(est_mass_g, 1),
            "print_bed_size_mm": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
        }
        mat_tag = "PLA-CF   " if is_cf else "PLA Matte"
        print(f"  [OK] {stl_name:36s} | {mat_tag} | {vol_cm3:6.2f} cm3 | ~{est_mass_g:5.1f} g | "
              f"print box {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")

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
        "version": "2.1-pla-cf-matte-oring-rollers",
        "printable_materials": "100% PLA-CF (load/gears) + PLA Matte (covers/base) — ZERO TPU or PETG required",
        "roller_traction": "2x ID 20mm x CS 3.0-3.5mm O-Rings (Drive) + 1x ID 18mm x CS 3.0-3.5mm O-Ring (Idler)",
        "motor_preset": p.motor_preset,
        "external_gear_ratio": f"{p.gear_z_driven}:{p.gear_z_pinion} (4.0:1)",
        "spring_spec": "DeviceMart CoreCNT CF10-25 Yellow (OD 10mm, ID 5mm, L 25mm) x2",
        "driver": "DRV8876 Carrier (built-in IPROPI current sense)",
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
            "PLA_CF": round(total_pla_cf_g, 1),
            "PLA_Matte": round(total_pla_matte_g, 1),
            "total": round(total_pla_cf_g + total_pla_matte_g, 1),
        },
        "parts": part_stats,
    }
    report_path = REPO_ROOT / "exports" / "assembly_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nTotal estimated filament: PLA-CF ~{total_pla_cf_g:.1f} g + PLA Matte ~{total_pla_matte_g:.1f} g = {total_pla_cf_g + total_pla_matte_g:.1f} g")
    print(f"Saved report to: {report_path}")


if __name__ == "__main__":
    main()
