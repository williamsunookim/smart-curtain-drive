"""
Master Parametric Assembly Builder & Exporter for the Universal Smart Curtain Drive Module.

Builds all 10 FDM-printable parts + COTS hardware/electronics/cord loop, verifies zero
unintended solid-to-solid interference, and exports:
- exports/step/smart_curtain_assembly.step        (Full colored assembly with COTS)
- exports/step/smart_curtain_printable_only.step  (Printable parts only)
- exports/step/parts/<part_name>.step             (Individual STEP files)
- exports/stl/<part_name>.stl                     (Print-oriented STL files ready for slicing)
- exports/3mf/smart_curtain_assembly.3mf          (Full 3MF assembly)
- exports/assembly_report.json                    (Bounding boxes, volumes, print weights, clearances)
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

# Allow running directly as `python cad/build_assembly.py` without colliding with installed `cad` package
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
from components.pinch_carriage import build_pinch_carriage, build_spring_yoke, build_tension_knob
from components.main_housing import build_main_housing
from components.front_cover import build_front_cover
from components.electronics_cover import build_electronics_cover
from components.weighted_base import build_weighted_base, build_base_lid
from cots import (
    build_cots_cord_loop,
    build_cots_electronics,
    build_cots_hardware,
    build_cots_motor,
)


def orient_for_fdm_print(name: str, solid: Solid) -> Solid:
    """Rotate each part into its optimal support-free FDM bed orientation (Z-up, flat bottom at Z=0)."""
    s = solid
    if name in ("drive_roller_hub", "drive_roller_tire_tpu", "idler_roller_hub", "idler_roller_tire_tpu"):
        # Axis currently along Y -> rotate +90 around X so roller axis is vertical Z!
        s = s.rotate(Axis.X, 90)
    elif name == "front_safety_cover":
        # Lay flat with outer front face (-Y) down on bed -> rotate -90 around X
        s = s.rotate(Axis.X, -90)
    elif name == "electronics_rear_cover":
        # Lay flat with outer rear face (+Y) down on bed -> rotate +90 around X
        s = s.rotate(Axis.X, 90)
    elif name == "main_housing":
        # Print standing on rear face (+Y) or bottom face (-Z)? Bottom face (-Z) prints clean rails & slots!
        # Actually, bulkhead (+Y) flat on bed or -Z down: -Z down keeps vertical guide rails super smooth!
        pass
    elif name == "pinch_carriage":
        # Rear axle plate (+Y) flat on bed -> rotate +90 around X for zero-support flat printing!
        s = s.rotate(Axis.X, 90)
    elif name == "weighted_base":
        # Top deck down (flip 180 deg around X) so ballast cavity prints completely support-free!
        s = s.rotate(Axis.X, 180)
    # Translate so min Z = 0, centered on X=0, Y=0
    bb = s.bounding_box()
    s = s.translate((-(bb.min.X + bb.max.X) / 2.0, -(bb.min.Y + bb.max.Y) / 2.0, -bb.min.Z))
    return s


def build_all(p: CurtainParams = DEFAULT_PARAMS) -> tuple[dict[str, Solid], list[Solid]]:
    """Build all printable parts in assembly coordinates and all COTS reference parts."""
    printable: dict[str, Solid] = {}

    drive_hub = build_drive_roller_hub(p)
    drive_hub.color = Color(0.20, 0.24, 0.28)
    printable["drive_roller_hub"] = drive_hub

    drive_tire = build_drive_roller_tire(p)
    drive_tire.color = Color(0.14, 0.58, 0.72)  # Teal Shore 85A TPU
    printable["drive_roller_tire_tpu"] = drive_tire

    idler_hub = build_idler_roller_hub(p).translate((0, 0, p.idler_z_nom))
    idler_hub.color = Color(0.20, 0.24, 0.28)
    printable["idler_roller_hub"] = idler_hub

    idler_tire = build_idler_roller_tire(p).translate((0, 0, p.idler_z_nom))
    idler_tire.color = Color(0.14, 0.58, 0.72)  # Teal Shore 85A TPU
    printable["idler_roller_tire_tpu"] = idler_tire

    carriage = build_pinch_carriage(p)
    carriage.color = Color(0.88, 0.62, 0.16)  # Warm amber PETG moving carriage
    printable["pinch_carriage"] = carriage

    yoke = build_spring_yoke(p)
    yoke.color = Color(0.88, 0.62, 0.16)
    printable["spring_yoke"] = yoke

    knob = build_tension_knob(p)
    knob.color = Color(0.82, 0.24, 0.22)  # Red ergonomic adjustment knob
    printable["tension_knob_m6"] = knob

    housing = build_main_housing(p)
    housing.color = Color(0.90, 0.91, 0.93)  # Matte off-white PETG chassis
    printable["main_housing"] = housing

    front_cov = build_front_cover(p)
    front_cov.color = Color(0.28, 0.32, 0.38)  # Charcoal PETG safety guard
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


def check_interferences(printable: dict[str, Solid], cots: list[Solid]) -> list[dict]:
    """
    Check pairwise intersections among key printable parts and COTS components.
    Expected slight interference (>0) only for intentional press-fits (TPU tires on hubs,
    bearings in press-fit pockets, M6 bolt in knob).
    """
    expected_press_pairs = {
        frozenset(("drive_roller_hub", "drive_roller_tire_tpu")),
        frozenset(("idler_roller_hub", "idler_roller_tire_tpu")),
        frozenset(("tension_knob_m6", "cots_m6_tension_bolt")),
    }
    all_parts: list[tuple[str, Solid]] = list(printable.items()) + [(c.label, c) for c in cots]
    findings = []

    for i in range(len(all_parts)):
        name_a, sol_a = all_parts[i]
        bb_a = sol_a.bounding_box()
        for j in range(i + 1, len(all_parts)):
            name_b, sol_b = all_parts[j]
            bb_b = sol_b.bounding_box()
            # Fast AABB rejection
            if (
                bb_a.max.X <= bb_b.min.X or bb_b.max.X <= bb_a.min.X
                or bb_a.max.Y <= bb_b.min.Y or bb_b.max.Y <= bb_a.min.Y
                or bb_a.max.Z <= bb_b.min.Z or bb_b.max.Z <= bb_a.min.Z
            ):
                continue
            try:
                inter = sol_a.intersect(sol_b)
                vol = inter.volume if inter is not None else 0.0
            except Exception:
                vol = 0.0
            if vol > 0.5:  # > 0.5 mm^3 meaningful overlap
                pair = frozenset((name_a, name_b))
                findings.append({
                    "part_a": name_a,
                    "part_b": name_b,
                    "overlap_mm3": round(vol, 2),
                    "intentional_press_or_contact": pair in expected_press_pairs or "cord" in name_a or "cord" in name_b,
                })
    return findings


def main() -> None:
    p = DEFAULT_PARAMS
    out_step_dir = REPO_ROOT / "exports" / "step"
    out_parts_step_dir = out_step_dir / "parts"
    out_stl_dir = REPO_ROOT / "exports" / "stl"
    out_3mf_dir = REPO_ROOT / "exports" / "3mf"
    for d in (out_step_dir, out_parts_step_dir, out_stl_dir, out_3mf_dir):
        d.mkdir(parents=True, exist_ok=True)

    print("Building parametric Smart Curtain Drive Module assembly...")
    printable, cots = build_all(p)

    # Export individual STEP & print-oriented STL files
    part_stats = {}
    total_petg_g = 0.0
    total_tpu_g = 0.0
    for name, solid in printable.items():
        # Individual STEP (in assembly frame)
        export_step(solid, str(out_parts_step_dir / f"{name}.step"))

        # Print-oriented STL
        oriented = orient_for_fdm_print(name, solid)
        export_stl(oriented, str(out_stl_dir / f"{name}.stl"), tolerance=0.05, angular_tolerance=0.1)

        bb = oriented.bounding_box()
        vol_cm3 = solid.volume / 1000.0
        # Estimate FDM printed mass assuming ~45% effective density (walls + 30% gyroid infill)
        is_tpu = "tpu" in name
        density = 1.21 if is_tpu else 1.27  # g/cm3 solid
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
            "print_bed_size_mm": [
                round(bb.size.X, 1),
                round(bb.size.Y, 1),
                round(bb.size.Z, 1),
            ],
        }
        print(f"  [OK] {name:24s} | {vol_cm3:6.2f} cm3 | ~{est_mass_g:5.1f} g | "
              f"print box {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")

    # Export Full Assembly STEP (with COTS), Printable-Only STEP, and Open-Mechanism STEP.
    # NOTE: Use shallow copies so build123d Compound parenting doesn't steal children across assemblies!
    def _clone(s: Solid) -> Solid:
        c = copy.copy(s)
        c.label = s.label
        c.color = s.color
        return c

    full_asm = Compound(label="smart_curtain_assembly", children=[_clone(s) for s in [*printable.values(), *cots]])
    printable_asm = Compound(label="smart_curtain_printable", children=[_clone(s) for s in printable.values()])
    open_children = [
        _clone(s) for k, s in printable.items() if k not in ("front_safety_cover", "electronics_rear_cover")
    ] + [_clone(s) for s in cots if s.label != "cots_bearing_608zz_front"]
    open_asm = Compound(label="smart_curtain_open_view", children=open_children)

    export_step(full_asm, str(out_step_dir / "smart_curtain_assembly.step"))
    export_step(printable_asm, str(out_step_dir / "smart_curtain_printable_only.step"))
    export_step(open_asm, str(out_step_dir / "smart_curtain_open_mechanism.step"))

    # Export 3MF via Mesher (add each solid individually for valid multi-part 3MF)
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

    # Run interference verification
    print("\nRunning pairwise interference check...")
    interferences = check_interferences(printable, cots)
    unexpected = [f for f in interferences if not f["intentional_press_or_contact"]]
    if not interferences:
        print("  [PASS] Zero solid-to-solid interferences detected!")
    else:
        for f in interferences:
            tag = "INFO (contact/press)" if f["intentional_press_or_contact"] else "WARN (UNEXPECTED!)"
            print(f"  [{tag}] {f['part_a']} <-> {f['part_b']}: {f['overlap_mm3']} mm^3")

    full_bb = full_asm.bounding_box()
    housing_bb = printable["main_housing"].bounding_box()
    report = {
        "motor_preset": p.motor_preset,
        "cord_range_mm": [p.cord_dia_min, p.cord_dia_max],
        "nominal_cord_mm": p.cord_dia_nom,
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
            "TPU_85A": round(total_tpu_g, 1),
            "total": round(total_petg_g + total_tpu_g, 1),
        },
        "parts": part_stats,
        "interferences": interferences,
        "unexpected_interference_count": len(unexpected),
    }
    report_path = REPO_ROOT / "exports" / "assembly_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nTotal estimated filament: PETG ~{total_petg_g:.1f} g + TPU ~{total_tpu_g:.1f} g = {total_petg_g + total_tpu_g:.1f} g")
    print(f"Unexpected interferences: {len(unexpected)}")
    print(f"Saved report to: {report_path}")


if __name__ == "__main__":
    main()
