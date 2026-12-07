"""
Dual-Mode Weighted Floor Stand & Hanging Counterweight Pod (v2.0 — Matches 94 x 115 mm Geared Chassis).

Includes printable TPU anti-slip foot pad generator (`build_tpu_foot_pad`) so zero rubber feet need to be purchased!
"""

from __future__ import annotations

from build123d import (
    Axis,
    Box,
    BuildPart,
    Cylinder,
    Locations,
    Mode,
    Solid,
    fillet,
)

from params import CurtainParams, DEFAULT_PARAMS


def build_weighted_base(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    bw = p.base_width  # 132.0 mm
    bd = p.base_depth  # 114.0 mm
    y_center = p.base_y_center  # +42.0 mm (spans Y = -15 to +99)

    z_top = p.housing_bot_z  # -58.0
    z_arch_bot = z_top - p.base_arch_height  # -76.0
    z_bot = z_arch_bot - p.base_ballast_height  # -104.0

    wall = 4.0

    with BuildPart() as part:
        # 1. Lower Wide Anti-Tip Ballast Pod with generous R6.0 floor-safety corners + R2.5 top perimeter fillet!
        with Locations((0, y_center, (z_arch_bot + z_bot) / 2.0)):
            Box(bw, bd, p.base_ballast_height)
        fillet(part.edges().filter_by(Axis.Z), radius=6.0)
        pod_top_edges = [e for e in part.edges() if abs(e.center().Z - z_arch_bot) < 0.2]
        if pod_top_edges:
            fillet(pod_top_edges, radius=2.5)

        # 2. Left & Right Riser Pillars forming 18 mm Open Finger-Access Saddle Arch under M6 Tension Knob
        # Main housing width = 94 mm (X in [-47, +47]). Pillars sit at X in [-47, -27] and [+27, +47],
        # leaving a wide 54 mm x 18 mm open tunnel centered on X = 0 for reaching the M6 Tension Knob!
        pillar_w = 20.0
        pillar_x = p.housing_width / 2.0 - pillar_w / 2.0  # 37.0 mm (directly under base_mount_holes at +/-38!)
        pillar_d = 90.0  # Spans Y = +4 to +94 (completely clears front tension knob at Y = 0.1!)
        pillar_y_mid = 49.0
        for x_sign in (-1, 1):
            with Locations((x_sign * pillar_x, pillar_y_mid, (z_top + z_arch_bot) / 2.0)):
                Box(pillar_w, pillar_d, p.base_arch_height)
        # Round vertical edges of the arch pillars (R2.5) for smooth finger comfort!
        arch_v_edges = [
            e for e in part.edges().filter_by(Axis.Z)
            if e.center().Z > z_arch_bot + 1.0
        ]
        if arch_v_edges:
            fillet(arch_v_edges, radius=2.5)

        # 3. Hollow Out Fillable Ballast / 3S 18650 Cavity from Bottom Face (Z = -104 up to -80)
        cav_w = bw - 2.0 * wall - 8.0  # 116.0 mm
        cav_d = bd - 2.0 * wall - 8.0  # 98.0 mm
        cav_h = p.base_ballast_height - 4.0  # 24.0 mm (~270 cm^3 capacity -> holds >1.3 kg ballast!)
        with Locations((0, y_center, z_bot + cav_h / 2.0 - 0.5)):
            Box(cav_w, cav_d, cav_h + 1.0, mode=Mode.SUBTRACT)

        # Recessed step around bottom opening for flush 3.2 mm Base Lid (rounded corners R4.0!)
        lid_w = cav_w + 8.0  # 124.0 mm
        lid_d = cav_d + 8.0  # 106.0 mm
        with Locations((0, y_center, z_bot + 1.6 - 0.5)):
            Box(lid_w + 0.5, lid_d + 0.5, 4.2, mode=Mode.SUBTRACT)

        # 4. 4x Solid Internal Corner Bosses for M4 Base Lid Screws (prevents corner breakout into ballast cavity!)
        boss_z_bot = z_bot + 3.2  # Flush with top of lid recess
        boss_z_top = z_arch_bot - 4.0  # Flush with ballast cavity ceiling
        boss_h = boss_z_top - boss_z_bot
        for sx in (-1, 1):
            for sy in (-1, 1):
                lx = sx * (lid_w / 2.0 - 3.0)
                ly = y_center + sy * (lid_d / 2.0 - 3.0)
                with Locations((lx, ly, (boss_z_bot + boss_z_top) / 2.0)):
                    Cylinder(radius=5.0, height=boss_h)

        # 5. 4x M4 UPWARD Counterbored Through-Holes from Open Bottom Ballast Bay -> Main Housing!
        # Ballast cavity ceiling is at Z = z_arch_bot - 4.0 (-84.0), pillar top is Z = -58.0 (total 26 mm).
        # Counterbore Ø9.2 mm from Z = -84.0 up to Z = -68.0 (16 mm deep) leaves 10 mm solid clamping bridge ->
        # Standard M4 x 18/20 mm bolt enters 100% straight UP from open bottom cavity with zero obstruction!
        for bx, by in p.base_mount_holes:
            # Through clearance bore (Ø4.4 mm) from Z = -84.5 up to -57.5
            with Locations((bx, by, (z_top + z_arch_bot - 4.0) / 2.0)):
                Cylinder(radius=(4.0 + p.tol_screw_clear) / 2.0, height=p.base_arch_height + 6.0, mode=Mode.SUBTRACT)
            # Deep socket/head counterbore (Ø9.2 mm) from bottom cavity ceiling up to Z = -68.0
            cb_h = (z_top - 10.0) - (z_arch_bot - 4.5)
            with Locations((bx, by, (z_arch_bot - 4.5) + cb_h / 2.0)):
                Cylinder(radius=4.6, height=cb_h, mode=Mode.SUBTRACT)

        # 6. 4x M4 Screw Holes on Bottom Corner Bosses for Securing `base_lid`
        for sx in (-1, 1):
            for sy in (-1, 1):
                lx = sx * (lid_w / 2.0 - 3.0)
                ly = y_center + sy * (lid_d / 2.0 - 3.0)
                with Locations((lx, ly, z_bot + 7.2)):
                    Cylinder(radius=1.75, height=10.0, mode=Mode.SUBTRACT)

    solid = part.part
    solid.label = "weighted_base"
    return solid


def build_base_lid(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    bw = p.base_width
    bd = p.base_depth
    y_center = p.base_y_center
    z_bot = p.housing_bot_z - p.base_arch_height - p.base_ballast_height  # -104.0

    wall = 4.0
    lid_w = bw - 2.0 * wall  # 124.0 mm
    lid_d = bd - 2.0 * wall  # 106.0 mm
    lid_t = 3.2

    with BuildPart() as part:
        with Locations((0, y_center, z_bot + lid_t / 2.0)):
            Box(lid_w, lid_d, lid_t)
        fillet(part.edges().filter_by(Axis.Z), radius=3.0)

        # 4x Recessed Printable TPU Foot Pad Pockets (Ø16 mm x 1.5 mm deep)
        for sx in (-1, 1):
            for sy in (-1, 1):
                fx = sx * (lid_w / 2.0 - 15.0)
                fy = y_center + sy * (lid_d / 2.0 - 15.0)
                with Locations((fx, fy, z_bot + p.base_foot_depth / 2.0 - 0.1)):
                    Cylinder(radius=p.base_foot_dia / 2.0, height=p.base_foot_depth + 0.2, mode=Mode.SUBTRACT)

        # Central Counterweight Strap / Carabiner Anchor Slots (flush for floor mode!)
        for sx in (-1, 1):
            with Locations((sx * 7.0, y_center, z_bot + lid_t / 2.0)):
                Box(6.0, 24.0, lid_t + 2.0, mode=Mode.SUBTRACT)

        # 4x Lid Mounting Screw Holes
        for sx in (-1, 1):
            for sy in (-1, 1):
                lx = sx * (lid_w / 2.0 - 3.0)
                ly = y_center + sy * (lid_d / 2.0 - 3.0)
                with Locations((lx, ly, z_bot + lid_t / 2.0)):
                    Cylinder(radius=2.2, height=lid_t + 2.0, mode=Mode.SUBTRACT)

    solid = part.part
    solid.label = "weighted_base_lid"
    return solid


def build_tpu_foot_pad(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """Single printable Shore 85A TPU anti-slip foot pad (print 4x -> replaces bought rubber feet!)."""
    with BuildPart() as part:
        Cylinder(radius=(p.base_foot_dia - 0.3) / 2.0, height=2.5)
    solid = part.part
    solid.label = "tpu_foot_pad_x4"
    return solid


if __name__ == "__main__":
    wb = build_weighted_base()
    bl = build_base_lid()
    print("Weighted Base v2 bbox:", wb.bounding_box())
    print("Base Lid v2 bbox:", bl.bounding_box())
