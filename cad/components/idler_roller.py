"""
Pinch Idler Roller Assembly (v2.1 — 100% PLA-CF Single-Piece Hub + Central Standard Rubber O-Ring, ZERO TPU!).

Design:
- Single rigid PLA-CF hub (`idler_roller_pla_cf`) holding 2x stacked 625ZZ bearings (5x16x5 mm).
- Single central O-ring groove at Y = 0 seats 1x standard ID 18 mm x CS 3.0-3.5 mm Rubber/Silicone O-Ring.
- The protruding 3.1 mm wide rubber O-ring nests directly into the rubber V-valley between the
  Drive Roller's twin O-rings -> 3-point pure rubber pinch for 1 mm to 5 mm Dyneema cords with ZERO rim collision!
"""

from __future__ import annotations

from build123d import (
    Axis,
    BuildLine,
    BuildPart,
    BuildSketch,
    Cylinder,
    Locations,
    Mode,
    Plane,
    Polyline,
    Solid,
    make_face,
    revolve,
)

from params import CurtainParams, DEFAULT_PARAMS


def build_idler_roller_pla_cf(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """Single-piece PLA-CF pinch idler holding 2x 625ZZ bearings + 1x central O-ring seat."""
    w = p.roller_width  # 12.0 mm
    r_cheek = p.idler_hub_od / 2.0  # 10.3 mm (stays > 3 mm clear of Drive Roller outer flanges!)
    r_root = p.idler_oring_root_dia / 2.0  # 9.4 mm (1.4 mm wall over 8.0 mm 625ZZ outer radius -> crisp & strong!)
    r_brg = (p.idler_bearing_od + p.tol_bearing) / 2.0  # 8.075 mm
    r_bore_lip = p.idler_bearing_od / 2.0 - 1.4  # 6.6 mm inner spacer lip
    gw = 1.75  # Half-width of central O-ring groove (3.5 mm wide)

    with BuildPart() as part:
        # 1. Revolved outer profile with central O-ring groove at Z = 0
        with BuildSketch(Plane.XZ):
            with BuildLine():
                pts = [
                    (r_bore_lip, -w / 2.0),
                    (r_cheek - 0.5, -w / 2.0),
                    (r_cheek, -w / 2.0 + 0.5),
                    (r_cheek, -gw - 0.3),
                    (r_root, -gw + 0.4),
                    (r_root, gw - 0.4),
                    (r_cheek, gw + 0.3),
                    (r_cheek, w / 2.0 - 0.5),
                    (r_cheek - 0.5, w / 2.0),
                    (r_bore_lip, w / 2.0),
                    (r_bore_lip, -w / 2.0),
                ]
                Polyline(*pts, close=True)
            make_face()
        revolve(axis=Axis.Z, revolution_arc=360)

        # 2. Dual 625ZZ bearing pockets from both ends (leaves 1.0 mm inner retention rib at Z = 0)
        pocket_depth = (w - 1.0) / 2.0  # 5.5 mm per side
        for z_sign in (-1, 1):
            with Locations((0, 0, z_sign * (w / 2.0 - pocket_depth / 2.0))):
                Cylinder(radius=r_brg, height=pocket_depth + 0.2, mode=Mode.SUBTRACT)

        # 3. Central through-bore clearing M5 idler axle
        Cylinder(radius=r_bore_lip, height=w + 1.0, mode=Mode.SUBTRACT)

    solid = part.part.rotate(Axis.X, -90)
    solid.label = "idler_roller_pla_cf"
    return solid


if __name__ == "__main__":
    ir = build_idler_roller_pla_cf()
    print("Idler Roller PLA-CF bbox:", ir.bounding_box())
