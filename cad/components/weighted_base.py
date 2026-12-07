"""
Dual-Mode Weighted Floor Stand & Hanging Counterweight Pod (`weighted_base` + `base_lid`).

Solves two critical real-world challenges without wall drilling:
1. Anti-Climb Anchoring & Anti-Tip Floor Stability:
   - Wide 124 x 96 mm low-CG base with 4 recessed Ø16 mm silicone anti-slip foot pads.
   - Internal 108 x 80 x 22 mm (~190 cm^3) fillable ballast chamber holding up to ~1.0 kg
     of steel shot / M10 nuts / washers, OR a 3S 18650 Li-ion battery pack + steel weights.
   - Integral bottom counterweight anchor loop on `base_lid` so an auxiliary 1-2 kg weight bag
     or gym plate can be hung underneath in Hanging Mode for heavy blackout curtains (15-25 N).
2. Ergonomic Tension Access:
   - 18 mm tall open front-and-back Finger-Access Arch (Z = -76 to -58 mm) directly beneath
     the Main Housing gives unobstructed thumb/forefinger access to the central M6 Pinch Tension Knob
     without unbolting the module from the base!
"""

from __future__ import annotations

from build123d import (
    Box,
    BuildPart,
    Cylinder,
    Locations,
    Mode,
    Solid,
)

from params import CurtainParams, DEFAULT_PARAMS


def build_weighted_base(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    bw = p.base_width  # 124.0 mm
    bd = p.base_depth  # 96.0 mm
    # Align Y center roughly with the full module (Y = -12 to +84 -> center Y = +36.0)
    y_center = 34.0

    z_top = p.housing_bot_z  # -58.0 (mates directly to Main Housing bottom)
    z_arch_bot = z_top - p.base_arch_height  # -76.0
    z_bot = z_arch_bot - p.base_ballast_height  # -104.0

    wall = 4.0

    with BuildPart() as part:
        # 1. Lower Wide Anti-Tip Ballast Pod (Z = -104 to -76, height = 28 mm)
        with Locations((0, y_center, (z_arch_bot + z_bot) / 2.0)):
            Box(bw, bd, p.base_ballast_height)

        # 2. Left & Right Riser Pillars forming the 18 mm Open Finger-Access Saddle Arch
        # Main housing width = 86 mm (X in [-43, +43]). Pillars sit at X in [-43, -24] and [+24, +43],
        # leaving a wide 48 mm x 18 mm open tunnel centered on X = 0 for reaching the M6 Tension Knob!
        pillar_w = 19.0
        pillar_x = 43.0 - pillar_w / 2.0  # 33.5 mm (directly under base_mount_holes at X = +/- 34!)
        pillar_d = 76.0  # Spans Y = +2 to +78 (clears front knob at Y = 0.1 completely from the front!)
        pillar_y_mid = 40.0
        for x_sign in (-1, 1):
            with Locations((x_sign * pillar_x, pillar_y_mid, (z_top + z_arch_bot) / 2.0)):
                Box(pillar_w, pillar_d, p.base_arch_height)

        # 3. Hollow Out Fillable Ballast / 3S 18650 Battery Cavity from Bottom Face (Z = -104 up to -80)
        cav_w = bw - 2.0 * wall - 8.0  # 108.0 mm
        cav_d = bd - 2.0 * wall - 8.0  # 80.0 mm
        cav_h = p.base_ballast_height - 4.0  # 24.0 mm (leaves 4.0 mm solid top deck)
        with Locations((0, y_center, z_bot + cav_h / 2.0 - 0.5)):
            Box(cav_w, cav_d, cav_h + 1.0, mode=Mode.SUBTRACT)

        # Recessed step around bottom opening for flush 3.2 mm Base Lid
        lid_w = cav_w + 8.0  # 116.0 mm
        lid_d = cav_d + 8.0  # 88.0 mm
        with Locations((0, y_center, z_bot + 1.6 - 0.5)):
            Box(lid_w + 0.5, lid_d + 0.5, 4.2, mode=Mode.SUBTRACT)

        # 4. Internal Wiring Pass-Through Hole (for optional 3S 18650 battery cable up into rear bay)
        with Locations((34.0, 68.0, z_arch_bot - 1.0)):
            Cylinder(radius=4.5, height=30.0, mode=Mode.SUBTRACT)

        # 5. 4x M4 Mounting Bores on Top of Riser Pillars matching Main Housing `base_mount_holes`
        for bx, by in p.base_mount_holes:
            with Locations((bx, by, z_top - 6.0)):
                Cylinder(radius=2.7, height=12.5, mode=Mode.SUBTRACT)  # M4 heat-set insert

        # 6. 4x M4 Screw Holes on Bottom Rim for Securing `base_lid`
        for sx in (-1, 1):
            for sy in (-1, 1):
                lx = sx * (lid_w / 2.0 - 3.0)
                ly = y_center + sy * (lid_d / 2.0 - 3.0)
                with Locations((lx, ly, z_bot + 6.5)):
                    Cylinder(radius=1.75, height=10.0, mode=Mode.SUBTRACT)  # M3.5 / M4 self-tap

        # 7. 4x Auxiliary Tie-Down / Clamp Slots on Outer Side Wings (for optional window-sill clamp or extra weights)
        for sx in (-1, 1):
            for sy in (-1, 1):
                with Locations((sx * (bw / 2.0 - 7.0), y_center + sy * 24.0, z_arch_bot - 14.0)):
                    Cylinder(radius=2.6, height=p.base_ballast_height + 2.0, mode=Mode.SUBTRACT)

    solid = part.part
    solid.label = "weighted_base"
    return solid


def build_base_lid(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """
    Flush bottom lid sealing the ballast/battery cavity.
    Includes 4x Ø16 mm recessed silicone foot pad pockets + central recessed counterweight hanging bar.
    """
    bw = p.base_width
    bd = p.base_depth
    y_center = 34.0
    z_bot = p.housing_bot_z - p.base_arch_height - p.base_ballast_height  # -104.0

    wall = 4.0
    lid_w = bw - 2.0 * wall  # 116.0 mm
    lid_d = bd - 2.0 * wall  # 88.0 mm
    lid_t = 3.2

    with BuildPart() as part:
        with Locations((0, y_center, z_bot + lid_t / 2.0)):
            Box(lid_w, lid_d, lid_t)

        # 4x Recessed Silicone Anti-Slip Foot Pad Pockets (Ø16 mm x 1.5 mm deep)
        for sx in (-1, 1):
            for sy in (-1, 1):
                fx = sx * (lid_w / 2.0 - 14.0)
                fy = y_center + sy * (lid_d / 2.0 - 14.0)
                with Locations((fx, fy, z_bot + p.base_foot_depth / 2.0 - 0.1)):
                    Cylinder(radius=p.base_foot_dia / 2.0, height=p.base_foot_depth + 0.2, mode=Mode.SUBTRACT)

        # Central Counterweight Strap / Carabiner Anchor Slots (flush with floor so floor-stand mode stays flat!)
        # Two parallel 6 x 22 mm slots separated by an 8 mm central bridge bar -> loop a strap/hook for Hanging Mode!
        for sx in (-1, 1):
            with Locations((sx * 7.0, y_center, z_bot + lid_t / 2.0)):
                Box(6.0, 22.0, lid_t + 2.0, mode=Mode.SUBTRACT)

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


if __name__ == "__main__":
    wb = build_weighted_base()
    bl = build_base_lid()
    print("Weighted Base bbox:", wb.bounding_box())
    print("Base Lid bbox:", bl.bounding_box())
