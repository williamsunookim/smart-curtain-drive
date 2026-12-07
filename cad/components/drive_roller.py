"""
Drive Roller Assembly (v2.1 — 100% PLA-CF Single-Piece Pulley + Dual Standard Rubber O-Rings, ZERO TPU!).

Design:
- Single rigid PLA-CF pulley (`drive_roller_pla_cf`) with integral 10 mm Hex Rear Drive Sleeve
  coupling directly into `gear_driven_48t`, M5x45 mm central through-bore, and front 625ZZ spacer boss.
- Two side-by-side perimeter O-ring grooves at Y = +/- 2.1 mm seat standard ID 20 mm x CS 3.0-3.5 mm
  NBR or VMQ Silicone O-rings (stretched ~9% over Ø21.8 mm groove root -> zero circumferential slip!).
- The gap between the two seated O-rings naturally forms a compliant 100% rubber V-valley at Y = 0:
  - 1.0 mm Dyneema cord wedges between BOTH rubber O-rings (high effective friction mu_eff > 0.35!).
  - 5.0 mm cord rides smoothly across both rubber O-rings.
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
    RegularPolygon,
    Solid,
    extrude,
    make_face,
    revolve,
)

from params import CurtainParams, DEFAULT_PARAMS


def build_drive_roller_pla_cf(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """Single-piece PLA-CF drive roller with dual O-ring grooves + 10 mm hex rear drive stem."""
    w = p.roller_width  # 12.0 mm (Y = -6.0 to +6.0)
    r_flange = p.drive_od / 2.0 - 0.5  # 13.5 mm outer cord-keeper cheek rims
    r_mid_rib = p.drive_hub_od / 2.0  # 12.2 mm center divider ridge between the 2 O-rings
    r_root = p.drive_oring_root_dia / 2.0  # 10.9 mm groove floor (stretches Ø20 mm ID O-ring ~9%)

    g_half = p.drive_oring_spacing / 2.0  # 2.1 mm center of each O-ring groove
    gw = 1.65  # Half-width of each O-ring groove (3.3 mm wide -> seats CS 3.0 or 3.5 mm O-ring!)

    hex_start_z = w / 2.0  # +6.0
    hex_end_z = p.gear_y_mid + p.gear_width / 2.0 + 0.1  # +23.9
    hex_len = hex_end_z - hex_start_z  # 17.9 mm
    front_shim_len = 1.2

    with BuildPart() as part:
        # 1. Revolved dual-O-ring grooved pulley body (in XZ plane around local Z)
        with BuildSketch(Plane.XZ):
            with BuildLine():
                pts = [
                    (2.5, -w / 2.0),
                    (r_flange - 0.5, -w / 2.0),
                    (r_flange, -w / 2.0 + 0.5),
                    (r_flange, -g_half - gw - 0.3),
                    # Left O-ring groove (centered at -g_half)
                    (r_root, -g_half - gw + 0.4),
                    (r_root, -g_half + gw - 0.4),
                    # Center divider rib (at Z=0, stays well below O-ring crests!)
                    (r_mid_rib, -g_half + gw + 0.15),
                    (r_mid_rib, g_half - gw - 0.15),
                    # Right O-ring groove (centered at +g_half)
                    (r_root, g_half - gw + 0.4),
                    (r_root, g_half + gw - 0.4),
                    (r_flange, g_half + gw + 0.3),
                    (r_flange, w / 2.0 - 0.5),
                    (r_flange - 0.5, w / 2.0),
                    (2.5, w / 2.0),
                    (2.5, -w / 2.0),
                ]
                Polyline(*pts, close=True)
            make_face()
        revolve(axis=Axis.Z, revolution_arc=360)

        # 2. Front inner-race spacer boss (Ø8.4 mm, 0.1 mm clear of front 625ZZ at Y=-7.3)
        with Locations((0, 0, -(w / 2.0 + front_shim_len / 2.0))):
            Cylinder(radius=4.2, height=front_shim_len)

        # 3. Rear 10 mm Hexagonal Drive Sleeve coupling directly into 48T Driven Gear
        with BuildSketch(Plane.XY.offset(hex_start_z)):
            RegularPolygon(radius=p.drive_hex_af / 1.73205, side_count=6)
        extrude(amount=hex_len)

        # 4. Central M5 steel bolt through-bore drilled 100% through roller + full hex sleeve!
        with Locations((0, 0, (hex_end_z - (w / 2.0 + front_shim_len)) / 2.0)):
            Cylinder(
                radius=(p.drive_shaft_dia + 0.30) / 2.0,
                height=w + hex_len + front_shim_len + 6.0,
                mode=Mode.SUBTRACT,
            )

    solid = part.part.rotate(Axis.X, -90)
    solid.label = "drive_roller_pla_cf"
    return solid


if __name__ == "__main__":
    dr = build_drive_roller_pla_cf()
    print("Drive Roller PLA-CF bbox:", dr.bounding_box())
