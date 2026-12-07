"""
Drive Roller Assembly (v2.0 — 4:1 Geared Drive Shaft Architecture):
1. Rigid PETG Hub (`drive_roller_hub`):
   - Clamps onto a unified M5x45 mm steel drive shaft riding in 2x 625ZZ bearings
     (front bearing in Front Safety Cover + rear bearing in Gearbox Motor Plate).
   - Integral 10 mm Hexagonal Rear Drive Sleeve extends through Bulkhead 1 (+11.8..+15.8)
     directly into the 48T Driven Gear (+16.8..+23.8) for zero-slip, high-torque coupling!
   - 6 axial spline keys lock the replaceable Shore 85A TPU V-cradle tire.
2. Replaceable Shore 85A TPU Tire (`drive_roller_tire_tpu`):
   - Shallow 120-deg V-cradle (depth 1.5 mm, mouth ~5.8 mm) + 24 axial micro-traction ribs.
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
    RegularPolygon,
    Solid,
    extrude,
    make_face,
    revolve,
)

from params import CurtainParams, DEFAULT_PARAMS


def build_drive_roller_hub(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """
    Build rigid PETG drive roller hub with integral 10 mm hex rear shaft extension
    connecting directly into `gear_driven_48t`. Centered at (0, 0, 0), axis along Y.
    """
    w = p.roller_width  # 12.0 mm (Y = -6.0 to +6.0)
    hub_r = p.drive_hub_od / 2.0  # 10.0 mm
    # Rear hex sleeve spans from Y = +6.0 all the way through Bulkhead 1 (+11.8..+15.8)
    # into the 48T gear (+16.8..+23.8) -> ends at Y = +24.0 (0.8 mm clear of gearbox_plate front at +24.8!)
    hex_start_z = w / 2.0          # +6.0 in local Z (becomes +Y)
    hex_end_z = p.gear_y_mid + p.gear_width / 2.0 + 0.1  # +23.9
    hex_len = hex_end_z - hex_start_z  # 17.9 mm

    # Front spacer boss extending from Y = -6.0 to -7.2 (0.1 mm clean clearance to front 625ZZ at -7.3)
    front_shim_len = 1.2

    with BuildPart() as part:
        # 1. Main cylindrical hub core (built along Z then rotated -90 around X so +Z -> +Y)
        Cylinder(radius=hub_r, height=w, align=(Align.CENTER, Align.CENTER, Align.CENTER))

        # 2. 6 axial spline keys preventing TPU tire circumferential slip
        with PolarLocations(radius=hub_r, count=6):
            Box(1.8, 2.2, w - 0.8, align=(Align.CENTER, Align.CENTER, Align.CENTER))

        # 3. Front inner-race spacer boss (Ø8.4 mm, touches 625ZZ inner race without rubbing outer race!)
        with Locations((0, 0, -(w / 2.0 + front_shim_len / 2.0))):
            Cylinder(radius=4.2, height=front_shim_len)

        # 4. Rear 10 mm Hexagonal Drive Sleeve coupling Drive Roller <-> 48T Driven Gear
        with BuildSketch(Plane.XY.offset(hex_start_z)):
            RegularPolygon(radius=p.drive_hex_af / 1.73205, side_count=6)
        extrude(amount=hex_len)

        # 5. Central M5 steel bolt through-bore drilled 100% through roller hub + full hex sleeve!
        with Locations((0, 0, (hex_end_z - (w / 2.0 + front_shim_len)) / 2.0)):
            Cylinder(
                radius=(p.drive_shaft_dia + 0.30) / 2.0,
                height=w + hex_len + front_shim_len + 6.0,
                mode=Mode.SUBTRACT,
            )

    solid = part.part.rotate(Axis.X, -90)
    solid.label = "drive_roller_hub"
    return solid


def build_drive_roller_tire(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """
    Build Shore 85A TPU / Silicone replaceable drive tire.
    Features a shallow 120-deg V-cradle (depth 1.5 mm, mouth ~5.8 mm) + 24 axial traction flutes.
    """
    w = p.roller_width
    r_outer = p.drive_od / 2.0
    r_root = p.drive_root_radius
    r_inner = p.drive_hub_od / 2.0 + 0.05
    half_mouth = p.drive_groove_top_width / 2.0
    root_flat_half = 0.35

    with BuildPart() as part:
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

        # Internal mating spline channels (6x)
        with PolarLocations(radius=r_inner, count=6):
            Box(2.1, 2.5, w + 1.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # 24 axial micro-traction flutes across V-cradle for slippery Dyneema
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
