"""
Rear Electronics Bay Cover (v2.0 — Always-On 12V 2-Pin Screw Terminal Block Access).

Features:
- Clean rectangular cutout aligned with the 12V 2-pin 5.08 mm Screw Terminal Block (KF301)
  mounted on the upper-left shelf so 12V power wires can be clamped/removed directly from outside.
- Ventilated cooling louvers aligned over DRV8876, Mini-360 Buck, and CHR-GM25-370-ABHL motor.
- 4x M3 countersunk mounting holes + notched inner alignment lip clear of corner bosses.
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


def build_electronics_cover(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    w = p.housing_width  # 94.0 mm
    z_top = p.housing_top_z
    z_bot = p.housing_bot_z
    h = z_top - z_bot
    z_mid = (z_top + z_bot) / 2.0

    y_front = p.housing_y_back  # +92.8
    thick = p.rear_cover_thickness  # 4.0 mm
    y_mid = y_front + thick / 2.0

    bay_w = w - 2.0 * p.wall_struct
    bay_h = h - 2.0 * p.wall_struct

    with BuildPart() as part:
        with Locations((0, y_mid, z_mid)):
            Box(w, thick, h)
        # Match main_housing R5.0 outer silhouette corners (along Axis.Y) + R1.5 rear face safety rounding!
        fillet(part.edges().filter_by(Axis.Y), radius=5.0)
        rear_edges = [e for e in part.edges() if abs(e.center().Y - (y_front + thick)) < 0.2]
        if rear_edges:
            fillet(rear_edges, radius=1.5)

        # Notched inner alignment lip (clear of 4 corner M3 bosses)
        with Locations((0, y_front - 0.9, z_mid)):
            Box(bay_w - 18.0, 1.8, bay_h - 1.2)
            Box(bay_w - 1.2, 1.8, bay_h - 18.0)
        with Locations((0, y_front - 0.9, z_mid)):
            Box(bay_w - 6.0, 2.4, bay_h - 6.0, mode=Mode.SUBTRACT)

        # Always-On 12V 2-Pin Screw Terminal Block Access Window (aligned with KF301 on raised shelf at X=-28, Z=+17.5!)
        # Screws face straight out +Y rear cover, wires enter cleanly through bottom half of window!
        with Locations((-28.0, y_mid, 17.5)):
            Box(14.0, thick + 3.0, 14.0, mode=Mode.SUBTRACT)

        # Cooling louver slots over DRV8876 / Buck / Motor (upper-right & lower bay)
        for zi in (12.0, 18.0, 24.0, 30.0):
            with Locations((18.0, y_mid, zi)):
                Box(36.0, thick + 2.0, 2.6, mode=Mode.SUBTRACT)
        for zi in (-22.0, -28.0, -34.0):
            with Locations((0.0, y_mid, zi)):
                Box(48.0, thick + 2.0, 2.6, mode=Mode.SUBTRACT)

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
    print("Rear Cover v2 bbox:", ec.bounding_box())
