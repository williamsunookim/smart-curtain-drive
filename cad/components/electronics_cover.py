"""
Rear Electronics Bay Cover for the Universal Smart Curtain Drive Module.

Features:
- Ventilated cooling louvers for the DRV8871 motor driver and 12V->5V buck converter.
- Panel-mount DC5521 barrel jack cutout (Ø11.5 mm) for 12V wall adapter or 3S battery input.
- Manual tactile Open/Stop/Close push-button opening (Ø12.2 mm panel-mount momentary switch).
- LED status pinhole & 4x M3 mounting holes.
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


def build_electronics_cover(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    w = p.housing_width
    z_top = p.housing_top_z
    z_bot = p.housing_bot_z
    h = z_top - z_bot
    z_mid = (z_top + z_bot) / 2.0

    y_front = p.housing_y_back  # +75.8
    thick = p.rear_cover_thickness  # 4.0 mm
    y_mid = y_front + thick / 2.0

    bay_w = w - 2.0 * p.wall_struct
    bay_h = h - 2.0 * p.wall_struct

    with BuildPart() as part:
        # Outer flat cover plate
        with Locations((0, y_mid, z_mid)):
            Box(w, thick, h)

        # Inner locating lip (fits 1.8 mm inside rear bay opening; notched clear of 4 corner bosses)
        with Locations((0, y_front - 0.9, z_mid)):
            Box(bay_w - 18.0, 1.8, bay_h - 1.2)
            Box(bay_w - 1.2, 1.8, bay_h - 18.0)
        with Locations((0, y_front - 0.9, z_mid)):
            Box(bay_w - 6.0, 2.4, bay_h - 6.0, mode=Mode.SUBTRACT)

        # Cooling louver slots in upper half (aligned with DRV8871 & Buck converter bay)
        for zi in (12.0, 18.0, 24.0, 30.0):
            with Locations((0, y_mid, zi)):
                Box(44.0, thick + 2.0, 2.6, mode=Mode.SUBTRACT)

        # Panel-mount DC5521 barrel jack hole (Ø11.5 mm) at lower-left
        with Locations((-20.0, y_mid, -34.0)):
            Cylinder(radius=5.75, height=thick + 4.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # Panel-mount manual Open/Stop/Close tactile button (Ø12.2 mm) at lower-right
        with Locations((20.0, y_mid, -34.0)):
            Cylinder(radius=6.1, height=thick + 4.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # Status LED viewing pinhole (Ø3.4 mm) at center-lower
        with Locations((0.0, y_mid, -34.0)):
            Cylinder(radius=1.7, height=thick + 4.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # 4x M3 countersunk screw holes matching Main Housing rear corner bosses
        for sx in (-1, 1):
            for sz in (-1, 1):
                bx = sx * (bay_w / 2.0 - 4.0)
                bz = z_mid + sz * (bay_h / 2.0 - 4.0)
                with Locations((bx, y_mid, bz)):
                    Cylinder(radius=1.75, height=thick + 4.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)
                with Locations((bx, y_front + thick - 0.9, bz)):
                    Cylinder(radius=3.2, height=2.2, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

    solid = part.part
    solid.label = "electronics_rear_cover"
    return solid


if __name__ == "__main__":
    ec = build_electronics_cover()
    print("Rear Cover bbox:", ec.bounding_box())
