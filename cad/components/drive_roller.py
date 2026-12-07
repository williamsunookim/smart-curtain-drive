"""
Drive Roller Assembly:
1. Rigid PETG/PLA Hub (D-shaft fit + M3 set-screw collar + front 608ZZ journal + 6 anti-slip spline keys)
2. Replaceable Shore 85A TPU / Silicone Tire (shallow 120-deg V-cradle + 24 axial micro-traction ribs)

Coordinate Frame:
- Centered at (0, 0, 0), rotational axis along Y.
- Tire spans Y in [-roller_width/2, +roller_width/2].
- Rear set-screw collar extends toward +Y (toward motor bulkhead).
- Front outboard Ø8 mm journal extends toward -Y (into Front Safety Cover 608ZZ bearing).
"""

from __future__ import annotations

import math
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
    RegularPolygon,
    Rot,
    Solid,
    extrude,
    fillet,
    make_face,
    revolve,
)

from params import CurtainParams, DEFAULT_PARAMS


def _d_shaft_bore_sketch(shaft_dia: float, d_flat: float, tol: float = 0.18):
    """Return a closed BuildSketch wire/face for a D-shaft hole in the local XY plane."""
    r = (shaft_dia + tol) / 2.0
    # Distance from center to flat face
    flat_offset = d_flat - shaft_dia / 2.0 + tol / 2.0
    with BuildSketch() as sk:
        with BuildLine():
            # Circle cut by flat at +X = flat_offset
            pass
    return r, flat_offset


def build_drive_roller_hub(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """Build rigid PETG drive roller hub centered at origin, axis along Y."""
    w = p.roller_width
    hub_r = p.drive_hub_od / 2.0
    collar_len = 4.2
    collar_r = 7.5
    shaft_r = (p.motor.shaft_dia + 0.18) / 2.0
    flat_offset = p.motor.shaft_d_flat - p.motor.shaft_dia / 2.0 + 0.10

    with BuildPart() as part:
        # Main cylindrical hub core (built along Z then rotated to Y)
        Cylinder(radius=hub_r, height=w, align=(Align.CENTER, Align.CENTER, Align.CENTER))

        # 6 axial spline keys around outer circumference to prevent TPU tire slip
        with PolarLocations(radius=hub_r, count=6):
            Box(1.8, 2.2, w - 0.8, align=(Align.CENTER, Align.CENTER, Align.CENTER))

        # Rear motor-side set-screw collar (+Z before rotation -> +Y after rotation)
        with Locations((0, 0, w / 2.0 + collar_len / 2.0)):
            Cylinder(radius=collar_r, height=collar_len)

        # Front outboard support shaft (-Z before rotation -> -Y after rotation)
        # Mates cleanly into 608ZZ bearing (ID 8 mm) in Front Safety Cover
        outboard_r = (p.drive_outboard_shaft_dia - 0.10) / 2.0
        with Locations((0, 0, -(w / 2.0 + p.drive_outboard_shaft_len / 2.0))):
            Cylinder(radius=outboard_r, height=p.drive_outboard_shaft_len)

        # Motor D-shaft bore from rear end into hub center
        bore_depth = w / 2.0 + collar_len + 2.5
        with Locations((0, 0, w / 2.0 + collar_len - bore_depth / 2.0)):
            Cylinder(radius=shaft_r, height=bore_depth, mode=Mode.SUBTRACT)
            # Add back D-flat key segment inside the bore
            d_pad_thick = shaft_r - flat_offset
            if d_pad_thick > 0.1:
                with Locations((flat_offset + d_pad_thick / 2.0, 0, 0)):
                    Box(d_pad_thick + 0.4, shaft_r * 2.0, bore_depth, mode=Mode.ADD)
                # Trim anything outside cylinder bore radius cleanly by intersecting bore pad?
                # Better: keep flat pad inside hub radius (hub_r > shaft_r, so it's safely inside)

        # Radial M3 set-screw hole on the flat side (+X) in the rear collar
        with Locations((collar_r / 2.0, 0, w / 2.0 + collar_len / 2.0)):
            Cylinder(
                radius=1.45,  # Self-tapping M3 or tap-ready bore into captive nut
                height=collar_r + 2.0,
                rotation=(0, 90, 0),
                mode=Mode.SUBTRACT,
            )

        # Captive M3 hex nut slot in rear collar on +X side
        with Locations((shaft_r + 2.3, 0, w / 2.0 + collar_len / 2.0)):
            Box(2.6, 5.8, collar_len + 0.2, mode=Mode.SUBTRACT)

    # Rotate so local +Z becomes world +Y (motor side = +Y, front cover = -Y)
    solid = part.part.rotate(Axis.X, -90)
    solid.label = "drive_roller_hub"
    return solid


def build_drive_roller_tire(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """
    Build Shore 85A TPU / Silicone replaceable drive tire.
    Features a shallow 120-deg V-cradle (depth 1.5 mm, mouth ~5.8 mm) so cords from
    1 mm to 5 mm center naturally, plus 24 axial micro-traction grooves for slippery Dyneema.
    """
    w = p.roller_width
    r_outer = p.drive_od / 2.0
    r_root = p.drive_root_radius
    r_inner = p.drive_hub_od / 2.0 + 0.05  # Snug interference fit on PETG hub
    half_mouth = p.drive_groove_top_width / 2.0
    root_flat_half = 0.35

    with BuildPart() as part:
        # Revolve cross-section in XZ plane around Z axis
        with BuildSketch(Plane.XZ):
            with BuildLine():
                pts = [
                    (r_inner, -w / 2.0),
                    (r_outer - 0.5, -w / 2.0),
                    (r_outer, -w / 2.0 + 0.5),
                    (r_outer, -half_mouth),
                    (r_root, -root_flat_half),
                    (r_root, root_flat_half),
                    (r_outer, half_mouth),
                    (r_outer, w / 2.0 - 0.5),
                    (r_outer - 0.5, w / 2.0),
                    (r_inner, w / 2.0),
                    (r_inner, -w / 2.0),
                ]
                Polyline(*pts, close=True)
            make_face()
        revolve(axis=Axis.Z, revolution_arc=360)

        # Cut internal mating spline channels (6x) matching hub keys
        with PolarLocations(radius=r_inner, count=6):
            Box(2.1, 2.5, w + 1.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # Cut 24 shallow axial micro-traction flutes across the V-cradle for high grip on Dyneema
        with PolarLocations(radius=r_root + 0.45, count=24):
            Cylinder(
                radius=0.55,
                height=p.drive_groove_top_width + 1.2,
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
                mode=Mode.SUBTRACT,
            )

    solid = part.part.rotate(Axis.X, -90)
    solid.label = "drive_roller_tire_tpu"
    return solid


if __name__ == "__main__":
    hub = build_drive_roller_hub()
    tire = build_drive_roller_tire()
    print("Drive Hub bbox:", hub.bounding_box())
    print("Drive Tire bbox:", tire.bounding_box())
