"""
Pinch Idler Roller Assembly:
1. Rigid PETG Hub housing 2x stacked 625ZZ (5x16x5 mm) ball bearings + 6 axial spline keys.
2. Crowned Shore 85A TPU Tire (OD 24 mm) with a 5.2 mm wide central convex pinch nose
   that nests cleanly inside the Drive Roller's 5.8 mm wide V-cradle mouth at 1 mm cord
   without rim collision, while compressing smoothly over 5 mm cords!

Coordinate Frame:
- Built centered at local origin (0, 0, 0), rotational axis along Y.
- Positioned in assembly at (0, 0, p.idler_z_nom).
"""

from __future__ import annotations

from build123d import (
    Align,
    Axis,
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    Cylinder,
    Locations,
    Mode,
    Plane,
    PolarLocations,
    Polyline,
    Solid,
    make_face,
    revolve,
)

from params import CurtainParams, DEFAULT_PARAMS


def build_idler_roller_hub(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """Rigid PETG core holding 2x 625ZZ bearings (5x16x5 mm)."""
    w = p.roller_width  # 12.0 mm
    r_hub = p.idler_hub_od / 2.0  # 9.8 mm
    r_brg = (p.idler_bearing_od + p.tol_bearing) / 2.0  # 8.075 mm
    r_bore_lip = p.idler_bearing_od / 2.0 - 1.4  # 6.6 mm central spacer lip between the 2 bearings
    brg_w = p.idler_bearing_w  # 5.0 mm each -> 10.0 mm total, 1.0 mm central rib + 0.5 mm chamfer recess

    with BuildPart() as part:
        Cylinder(radius=r_hub, height=w)

        # 6 axial spline keys to lock TPU tire against circumferential creep
        with PolarLocations(radius=r_hub, count=6):
            Box(1.4, 2.0, w - 1.0)

        # Bearing seat pockets from both ends (leaves 1.0 mm inner retention rib at Z=0)
        pocket_depth = (w - 1.0) / 2.0  # 5.5 mm per side for 5.0 mm 625ZZ bearing
        for z_sign in (-1, 1):
            with Locations((0, 0, z_sign * (w / 2.0 - pocket_depth / 2.0))):
                Cylinder(radius=r_brg, height=pocket_depth + 0.2, mode=Mode.SUBTRACT)

        # Central through-bore clearing the M5 idler axle & inner race
        Cylinder(radius=r_bore_lip, height=w + 1.0, mode=Mode.SUBTRACT)

    solid = part.part.rotate(Axis.X, -90)
    solid.label = "idler_roller_hub"
    return solid


def build_idler_roller_tire(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """
    Crowned Shore 85A TPU pinch tire.
    Central nose width (5.2 mm) is narrower than the drive roller V-cradle mouth (5.8 mm),
    preventing rim-to-rim collision when pinching a 1.0 mm Dyneema cord!
    """
    w = p.roller_width  # 12.0 mm
    r_outer = p.idler_od / 2.0  # 12.0 mm
    r_shoulder = r_outer - 1.6  # 10.4 mm relieved side cheeks
    r_inner = p.idler_hub_od / 2.0 + 0.05
    half_nose = p.idler_crown_width / 2.0  # 2.6 mm
    half_flat = 1.6  # Flat/crowned pinch contact zone at tip

    with BuildPart() as part:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                pts = [
                    (r_inner, -w / 2.0),
                    (r_shoulder, -w / 2.0),
                    (r_shoulder, -half_nose - 0.6),
                    (r_outer - 0.35, -half_nose),
                    (r_outer, -half_flat),
                    (r_outer, half_flat),
                    (r_outer - 0.35, half_nose),
                    (r_shoulder, half_nose + 0.6),
                    (r_shoulder, w / 2.0),
                    (r_inner, w / 2.0),
                    (r_inner, -w / 2.0),
                ]
                Polyline(*pts, close=True)
            make_face()
        revolve(axis=Axis.Z, revolution_arc=360)

        # Internal spline grooves matching hub keys
        with PolarLocations(radius=r_inner, count=6):
            Box(1.7, 2.3, w + 1.0, mode=Mode.SUBTRACT)

        # 24 subtle axial grip ribs across the crowned pinch nose
        with PolarLocations(radius=r_outer + 0.15, count=24):
            Cylinder(radius=0.40, height=p.idler_crown_width + 0.4, mode=Mode.SUBTRACT)

    solid = part.part.rotate(Axis.X, -90)
    solid.label = "idler_roller_tire_tpu"
    return solid


if __name__ == "__main__":
    hub = build_idler_roller_hub()
    tire = build_idler_roller_tire()
    print("Idler Hub bbox:", hub.bounding_box())
    print("Idler Tire bbox:", tire.bounding_box())
