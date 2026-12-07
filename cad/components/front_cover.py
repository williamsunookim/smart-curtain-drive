"""
Quick-Release Front Safety Cover (v2.0 — Unified 625ZZ Front Bearing).

Features:
- Encloses all rotating rollers completely (finger-safe 3.2 mm inspection grille).
- Houses a unified 625ZZ ball bearing (5x16x5 mm) at (0, -9.8, 0) supporting the front end
  of the M5x45 mm Drive Roller shaft (no 608ZZ needed!).
- Supports the front ends of both upper guide M5 bolts and provides a vertical guide slot
  for the M5 Pinch Idler Axle.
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


def build_front_cover(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    w = p.housing_width  # 94.0 mm
    z_top = p.housing_top_z  # +40.0
    z_bot = p.housing_bot_z  # -58.0
    h = z_top - z_bot  # 98.0 mm
    z_mid = (z_top + z_bot) / 2.0  # -9.0

    y_back = -p.cavity_depth / 2.0  # -6.7
    thick = p.front_cover_thickness  # 10.0 mm (Y = -6.7 to -16.7)
    y_front = y_back - thick  # -16.7
    y_mid = (y_back + y_front) / 2.0  # -11.7

    with BuildPart() as part:
        with Locations((0, y_mid, z_mid)):
            Box(w, thick, h)
        # Match main_housing R5.0 outer silhouette corners (along Axis.Y) + ergonomic R2.2 front face perimeter!
        fillet(part.edges().filter_by(Axis.Y), radius=5.0)
        front_edges = [e for e in part.edges() if abs(e.center().Y - y_front) < 0.2]
        if front_edges:
            fillet(front_edges, radius=2.2)

        # Inner clearance recess leaving 3.6 mm front face wall
        recess_d = thick - 3.6  # 6.4 mm
        with Locations((0, y_back - recess_d / 2.0 + 0.5, z_mid + 2.0)):
            Box(w - 22.0, recess_d + 1.0, h - 18.0, mode=Mode.SUBTRACT)

        # 1. Central Outboard 625ZZ Bearing Boss at (0, Y, 0)
        # Bearing spans Y = -7.3 to -12.3 (5.0 mm wide), retained by front wall + M5 bolt head!
        brg_boss_r = p.front_bearing_od / 2.0 + 3.2  # 11.2 mm
        with Locations((0, y_mid, 0)):
            Cylinder(radius=brg_boss_r, height=thick, rotation=(90, 0, 0), mode=Mode.ADD)
        with Locations((0, y_back - 3.0 + 0.2, 0)):
            Cylinder(
                radius=(p.front_bearing_od + p.tol_bearing) / 2.0,
                height=6.2,
                rotation=(90, 0, 0),
                mode=Mode.SUBTRACT,
            )
        # Front access hole for M5 drive bolt head (Ø9.5 mm)
        with Locations((0, y_front + 2.0, 0)):
            Cylinder(radius=4.8, height=5.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # 2. Twin Upper Guide Roller Support Bosses at (+/- guide_x, Y, guide_z)
        for x_sign in (-1, 1):
            with Locations((x_sign * p.guide_x, y_mid, p.guide_z)):
                Cylinder(radius=5.5, height=thick, rotation=(90, 0, 0), mode=Mode.ADD)
            with Locations((x_sign * p.guide_x, y_back - 3.2, p.guide_z)):
                Cylinder(
                    radius=(5.0 + 0.4) / 2.0,
                    height=7.0,
                    rotation=(90, 0, 0),
                    mode=Mode.SUBTRACT,
                )

        # 3. Vertical Outboard Support Slot Boss for M5 Pinch Idler Axle
        slot_z_mid = (p.idler_z_min + p.idler_z_max) / 2.0
        slot_len = p.carriage_stroke + 3.0
        with Locations((0, y_mid, slot_z_mid)):
            Box(13.0, thick, slot_len + 10.0, mode=Mode.ADD)
        with Locations((0, y_back - 3.6, slot_z_mid)):
            Box(5.5, 7.8, slot_len, mode=Mode.SUBTRACT)
        for z_end in (slot_z_mid + slot_len / 2.0, slot_z_mid - slot_len / 2.0):
            with Locations((0, y_back - 3.6, z_end)):
                Cylinder(radius=2.75, height=7.8, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # 4. Twin Top Cord Entry/Exit Relief Cutouts
        for x_sign in (-1, 1):
            with Locations((x_sign * 12.0, y_back - 2.0, z_top - 1.5)):
                Box(9.0, 6.0, 5.0, mode=Mode.SUBTRACT)

        # 5. Finger-Safe Visual Inspection Grille Slots (3.2 mm width)
        for x_sign in (-1, 1):
            for zi in (-10.0, -3.5, 3.0, 9.5):
                with Locations((x_sign * 25.0, y_front + 2.0, zi)):
                    Box(11.0, 6.0, 3.2, mode=Mode.SUBTRACT)

        # 6. 4x M4 Mounting Holes + Counterbores
        for mx, mz in p.cover_mount_holes:
            with Locations((mx, y_mid, mz)):
                Cylinder(
                    radius=(4.0 + p.tol_screw_clear) / 2.0,
                    height=thick + 2.0,
                    rotation=(90, 0, 0),
                    mode=Mode.SUBTRACT,
                )
            with Locations((mx, y_front + 1.8, mz)):
                Cylinder(radius=4.5, height=4.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

    solid = part.part
    solid.label = "front_safety_cover"
    return solid


if __name__ == "__main__":
    fc = build_front_cover()
    print("Front Cover v2 bbox:", fc.bounding_box())
