"""
Quick-Release Front Safety Cover for the Universal Smart Curtain Drive Module.

Safety & Structural Functions:
1. Completely encloses all rotating parts (drive roller, pinch idler, upper guide rollers)
   to prevent finger/hair/fabric entanglement.
2. Houses the outboard 608ZZ ball bearing (8x22x7 mm) at (0, -10.5, 0) providing double-shear
   support to the drive roller shaft under up to 70 N pinch force.
3. Supports the front ends of both upper guide M5 pins and features a vertical guide slot
   for the front end of the M5 Pinch Idler Axle.
4. Slotted visual inspection grille (< 3.8 mm slot width -> finger-safe!) lets the user verify
   cord seating without removing the cover.
5. Attaches with M4 thumbscrews for tool-less, 3-second no-cut cord loading.
"""

from __future__ import annotations

from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    Cylinder,
    Locations,
    Mode,
    Solid,
)

from params import CurtainParams, DEFAULT_PARAMS


def build_front_cover(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    w = p.housing_width  # 86.0 mm
    z_top = p.housing_top_z  # +40.0
    z_bot = p.housing_bot_z  # -58.0
    h = z_top - z_bot  # 98.0 mm
    z_mid = (z_top + z_bot) / 2.0  # -9.0

    y_back = -p.cavity_depth / 2.0  # -6.7 (mates flush against front face of Main Housing)
    thick = p.front_cover_thickness  # 11.5 mm (spans Y = -6.7 to -18.2)
    y_front = y_back - thick  # -18.2
    y_mid = (y_back + y_front) / 2.0  # -12.45

    with BuildPart() as part:
        # 1. Main front cover plate (solid slim faceplate: 4.5 mm thick at front, recessed cavity inside)
        with Locations((0, y_mid, z_mid)):
            Box(w, thick, h)

        # Carve inner clearance recess on the mating side (+Y = -6.7) leaving 3.8 mm front face thickness
        # and 10 mm perimeter flange for rigidity & M4 mounting holes
        recess_d = thick - 3.8  # 7.7 mm (Y from -6.7 to -14.4)
        with Locations((0, y_back - recess_d / 2.0 + 0.5, z_mid + 2.0)):
            Box(w - 22.0, recess_d + 1.0, h - 18.0, mode=Mode.SUBTRACT)

        # 2. Central Outboard 608ZZ Bearing Boss at (0, Y, 0)
        # Bearing sits from Y = -6.8 to -13.8 (7.0 mm wide), retained by 3.8 mm front wall + 0.6 mm lip
        brg_boss_r = p.front_bearing_od / 2.0 + 3.5  # 14.5 mm
        with Locations((0, y_mid, 0)):
            Cylinder(radius=brg_boss_r, height=thick, rotation=(90, 0, 0), mode=Mode.ADD)
        # 608ZZ press-fit bore from inner side (Y = -6.7 to -14.0, depth 7.3 mm)
        with Locations((0, y_back - 3.65 + 0.2, 0)):
            Cylinder(
                radius=(p.front_bearing_od + p.tol_bearing) / 2.0,
                height=7.7,
                rotation=(90, 0, 0),
                mode=Mode.SUBTRACT,
            )
        # Small center inspection/grease hole clearing the 8 mm journal shaft end
        with Locations((0, y_front + 2.0, 0)):
            Cylinder(radius=5.0, height=5.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # 3. Twin Upper Guide Roller Support Bosses at (+/- guide_x, Y, guide_z)
        # Supports front end of the M5 guide pins (spans from Y = -6.7 into cover; pin extends to Y = -11.5)
        for x_sign in (-1, 1):
            with Locations((x_sign * p.guide_x, y_mid, p.guide_z)):
                Cylinder(radius=5.5, height=thick, rotation=(90, 0, 0), mode=Mode.ADD)
            with Locations((x_sign * p.guide_x, y_back - 3.5, p.guide_z)):
                Cylinder(
                    radius=(5.0 + 0.4) / 2.0,
                    height=8.0,
                    rotation=(90, 0, 0),
                    mode=Mode.SUBTRACT,
                )

        # 4. Vertical Outboard Support Slot Boss for M5 Pinch Idler Axle (X = 0, Z = -23.5 to -34.5)
        # Allows the idler axle to slide smoothly while preventing cantilever tilt under pinch force!
        slot_z_mid = (p.idler_z_min + p.idler_z_max) / 2.0
        slot_len = p.carriage_stroke + 3.0  # 11.0 mm vertical travel clearance
        with Locations((0, y_mid, slot_z_mid)):
            Box(13.0, thick, slot_len + 10.0, mode=Mode.ADD)
        # Cut vertical slot (width 5.5 mm for M5 shaft) from inner face
        with Locations((0, y_back - 4.0, slot_z_mid)):
            Box(5.5, 9.0, slot_len, mode=Mode.SUBTRACT)
            Cylinder(radius=2.75, height=9.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)
        for z_end in (slot_z_mid + slot_len / 2.0, slot_z_mid - slot_len / 2.0):
            with Locations((0, y_back - 4.0, z_end)):
                Cylinder(radius=2.75, height=9.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # 5. Twin Top Cord Entry/Exit Relief Cutouts matching Main Housing top slots (X = +/- 12.0)
        for x_sign in (-1, 1):
            with Locations((x_sign * 12.0, y_back - 2.0, z_top - 1.5)):
                Box(9.0, 6.0, 5.0, mode=Mode.SUBTRACT)

        # 6. Finger-Safe Visual Inspection Grille Slots (slot width 3.2 mm < 4 mm finger-safe limit!)
        # Placed on Left & Right of drive roller (X = +/- 22 mm, Z = -12 to +10)
        for x_sign in (-1, 1):
            for zi in (-10.0, -3.5, 3.0, 9.5):
                with Locations((x_sign * 23.0, y_front + 2.0, zi)):
                    Box(10.0, 6.0, 3.2, mode=Mode.SUBTRACT)

        # 7. 4x M4 Mounting Holes + Counterbores for Tool-Less M4 Thumbscrews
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
    print("Front Cover bbox:", fc.bounding_box())
