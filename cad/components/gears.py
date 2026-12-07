"""
External 4:1 Involute Spur Gear Reduction Stage & Removable Gearbox Motor Plate.

Components:
1. `pinion_12t`: Module 1.0, 12T involute pinion mounted on CHR-GM25-370-ABHL Ø4 mm D-shaft.
   Because shaft torque is reduced 4x (~0.10 N·m), bare PETG D-bore handles full load without a brass coupler!
2. `driven_gear_48t`: Module 1.0, 48T involute driven gear (4.0:1 reduction -> 87.5 RPM, ~24 N cont pull)
   keyed directly onto the Drive Roller's 10 mm hexagonal drive sleeve + M5 central through-bolt.
3. `gearbox_plate`: Removable 4 mm structural plate at Y = +24.8..+28.8 holding the offset motor faceplate
   at (motor_x=28.0, motor_z=11.5) and the rear 625ZZ support bearing for the M5 Drive Shaft at (0, 0).
"""

from __future__ import annotations

import math
from build123d import (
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
)

from params import CurtainParams, DEFAULT_PARAMS


def _involute_gear_profile_pts(
    z_teeth: int,
    module: float,
    pressure_angle_deg: float = 20.0,
    clearance_radial: float = 0.25,
    backlash_angular_factor: float = 0.04,
) -> list[tuple[float, float]]:
    """
    Generate accurate 2D closed polygon points for a 20-deg involute spur gear
    centered at (0, 0) in the XY plane.
    """
    alpha = math.radians(pressure_angle_deg)
    r_pitch = 0.5 * module * z_teeth
    r_base = r_pitch * math.cos(alpha)
    r_add = r_pitch + 0.92 * module       # Slightly topped addendum for clean FDM clearance
    r_ded = max(2.2, r_pitch - (1.25 * module + clearance_radial * 0.2))

    # Half tooth angular thickness at pitch circle (slightly thinned for FDM backlash)
    pitch_angle = 2.0 * math.pi / z_teeth
    half_tooth_pitch = (0.25 - backlash_angular_factor) * pitch_angle
    inv_alpha = math.tan(alpha) - alpha
    half_tooth_base = half_tooth_pitch + inv_alpha

    def involute_pt(r: float, side: int, center_ang: float) -> tuple[float, float]:
        if r <= r_base:
            ang = center_ang + side * half_tooth_base
            return (r * math.cos(ang), r * math.sin(ang))
        phi = math.acos(min(1.0, r_base / r))
        inv_phi = math.tan(phi) - phi
        ang = center_ang + side * (half_tooth_base - inv_phi)
        return (r * math.cos(ang), r * math.sin(ang))

    pts: list[tuple[float, float]] = []
    n_flank = 5
    for k in range(z_teeth):
        c_ang = k * pitch_angle
        # Root fillet start (right side of previous valley)
        root_r_ang = c_ang - half_tooth_base - 0.06 * pitch_angle
        pts.append((r_ded * math.cos(root_r_ang), r_ded * math.sin(root_r_ang)))

        # Rising flank (side = -1)
        r_start = max(r_ded, r_base)
        for i in range(n_flank):
            r = r_start + (r_add - r_start) * (i / (n_flank - 1))
            pts.append(involute_pt(r, -1, c_ang))

        # Falling flank (side = +1)
        for i in range(n_flank - 1, -1, -1):
            r = r_start + (r_add - r_start) * (i / (n_flank - 1))
            pts.append(involute_pt(r, +1, c_ang))

        # Root valley end
        root_l_ang = c_ang + half_tooth_base + 0.06 * pitch_angle
        pts.append((r_ded * math.cos(root_l_ang), r_ded * math.sin(root_l_ang)))

    pts.append(pts[0])
    return pts


def build_pinion_12t(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """
    12T Module 1.0 Motor Pinion on CHR-GM25-370-ABHL Ø4 mm D-shaft.
    Centered at (p.motor_x, p.gear_y_mid, p.motor_z), axis along Y.
    """
    w = p.gear_width + 0.4  # 7.4 mm wide
    pts = _involute_gear_profile_pts(p.gear_z_pinion, p.gear_module, p.gear_pressure_angle_deg)

    shaft_r = (p.motor.shaft_dia + 0.16) / 2.0
    flat_offset = p.motor.shaft_d_flat - p.motor.shaft_dia / 2.0 + 0.08

    with BuildPart() as part:
        with BuildSketch(Plane.XY):
            with BuildLine():
                Polyline(*pts, close=True)
            make_face()
        extrude(amount=w / 2.0, both=True)

        # Ø4 mm D-shaft bore
        Cylinder(radius=shaft_r, height=w + 1.0, mode=Mode.SUBTRACT)
        d_pad = shaft_r - flat_offset
        if d_pad > 0.1:
            with Locations((flat_offset + d_pad / 2.0, 0, 0)):
                Box(d_pad + 0.3, shaft_r * 2.0, w, mode=Mode.ADD)
            # Re-clean outer bore lip outside gear root? (shaft_r=2.08 < root_r=4.75 -> fully inside gear body!)

    # Rotate local Z -> world +Y, align a tooth dead-center toward (0,0) along mesh line, then translate!
    # Mesh vector from driven (0,0) to pinion (motor_x, motor_z): angle in XZ plane = atan2(motor_z, motor_x)
    # Wait: after rotate(Axis.X, -90), local +X -> world +X, local +Y -> world -Z, local +Z -> world +Y!
    # So world (motor_x, motor_z) corresponds to local XY angle = atan2(-motor_z, motor_x).
    mesh_local_deg = math.degrees(math.atan2(-p.motor_z, p.motor_x))
    # Place a tooth of 12T pinion pointing directly back toward (0,0) at mesh_local_deg + 180 deg!
    solid = (
        part.part
        .rotate(Axis.Z, mesh_local_deg + 180.0)
        .rotate(Axis.X, -90)
        .translate((p.motor_x, p.gear_y_mid, p.motor_z))
    )
    solid.label = "gear_pinion_12t"
    return solid


def build_driven_gear_48t(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """
    48T Module 1.0 Driven Spur Gear (OD 50 mm, 4.0:1 reduction).
    Centered at (0, p.gear_y_mid, 0), axis along Y.
    Mates cleanly onto the Drive Roller Hub's 10 mm hexagonal drive sleeve + M5 central through-bolt.
    """
    w = p.gear_width  # 7.0 mm
    pts = _involute_gear_profile_pts(p.gear_z_driven, p.gear_module, p.gear_pressure_angle_deg)

    # Rotate 48T gear so a VALLEY sits dead-center on mesh_local_deg (tooth at 0 deg -> valley at +half_pitch = +3.75 deg)
    mesh_local_deg = math.degrees(math.atan2(-p.motor_z, p.motor_x))
    half_pitch_deg = 180.0 / p.gear_z_driven  # 3.75 deg

    with BuildPart() as part:
        with BuildSketch(Plane.XY):
            with BuildLine():
                Polyline(*pts, close=True)
            make_face()
        extrude(amount=w / 2.0, both=True)

        # 6 circular weight-reduction / cooling holes on Ø31 mm bolt circle
        with PolarLocations(radius=15.8, count=6):
            Cylinder(radius=4.0, height=w + 1.0, mode=Mode.SUBTRACT)

        # Central 10.0 mm Hex Drive Bore (aligned with Drive Roller Hub hex orientation BEFORE gear phase rotation!)
        # Cut hex bore AFTER rotating gear body, or rotate hex bore inversely by -(mesh_local_deg + half_pitch_deg)
        hex_af = p.drive_hex_af + 0.30
        with BuildSketch(Plane.XY.offset(-w / 2.0 - 0.2)):
            RegularPolygon(
                radius=hex_af / 1.73205,
                side_count=6,
                rotation=-(mesh_local_deg + half_pitch_deg),
            )
        extrude(amount=w + 0.4, mode=Mode.SUBTRACT)

    solid = (
        part.part
        .rotate(Axis.Z, mesh_local_deg + half_pitch_deg)
        .rotate(Axis.X, -90)
        .translate((0, p.gear_y_mid, 0))
    )
    solid.label = "gear_driven_48t"
    return solid


def build_gearbox_plate(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """
    Removable 4 mm structural motor & rear-bearing mounting plate at Y = +24.8..+28.8.
    Allows instant assembly/inspection of the 4:1 gear stage from the rear bay.
    """
    wall = p.wall_struct
    bay_w = p.housing_width - 2.0 * wall  # 87.6 mm
    bay_h = (p.housing_top_z - p.housing_bot_z) - 2.0 * wall  # 91.6 mm
    z_mid = (p.housing_top_z + p.housing_bot_z) / 2.0  # -9.0

    pw = bay_w - 0.6  # 87.0 mm (0.3 mm per-side slip fit inside rear bay)
    ph = bay_h - 0.6  # 91.0 mm
    pt = p.gearbox_plate_thickness  # 4.0 mm
    y_mid = (p.gearbox_plate_y_front + p.gearbox_plate_y_back) / 2.0  # +26.8

    with BuildPart() as part:
        with Locations((0, y_mid, z_mid)):
            Box(pw, pt, ph)

        # 1. Rear 625ZZ Drive Shaft Bearing Pocket at (0, y_mid, 0)
        # Add 1.5 mm boss on rear face (+Y) so full 5.0 mm bearing seats cleanly
        with Locations((0, p.gearbox_plate_y_back + 0.75, 0)):
            Cylinder(radius=p.front_bearing_od / 2.0 + 3.0, height=1.5, rotation=(90, 0, 0), mode=Mode.ADD)
        with Locations((0, p.gearbox_plate_y_back - 1.0, 0)):
            Cylinder(
                radius=(p.front_bearing_od + p.tol_bearing) / 2.0,
                height=5.2,
                rotation=(90, 0, 0),
                mode=Mode.SUBTRACT,
            )
        # M5 shaft clearance through front lip of bearing pocket
        with Locations((0, y_mid, 0)):
            Cylinder(radius=4.5, height=pt + 4.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # 2. Offset CHR-GM25-370-ABHL Motor Faceplate Pattern at (p.motor_x, y_mid, p.motor_z)
        with Locations((p.motor_x, y_mid, p.motor_z)):
            Cylinder(
                radius=(p.motor.boss_dia + 0.5) / 2.0,
                height=pt + 2.0,
                rotation=(90, 0, 0),
                mode=Mode.SUBTRACT,
            )
        for i in range(p.motor.mount_hole_count):
            ang = math.radians(i * (360.0 / p.motor.mount_hole_count))
            hx = p.motor_x + (p.motor.mount_bcd / 2.0) * math.cos(ang)
            hz = p.motor_z + (p.motor.mount_bcd / 2.0) * math.sin(ang)
            with Locations((hx, y_mid, hz)):
                Cylinder(
                    radius=(p.motor.mount_screw_dia + p.tol_screw_clear) / 2.0,
                    height=pt + 2.0,
                    rotation=(90, 0, 0),
                    mode=Mode.SUBTRACT,
                )

        # 3. 4x M3 Mounting Holes near corners (bolts into internal housing shelf bosses at Y = +24.8)
        for sx in (-1, 1):
            for sz in (-1, 1):
                mx = sx * (pw / 2.0 - 4.5)
                mz = z_mid + sz * (ph / 2.0 - 4.5)
                with Locations((mx, y_mid, mz)):
                    Cylinder(radius=1.7, height=pt + 2.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # 4. Lower Weight/Wire Relief Cutout (below 48T gear bottom Z = -25 -> Z in [-46, -30])
        with Locations((0, y_mid, -38.0)):
            Box(56.0, pt + 2.0, 14.0, mode=Mode.SUBTRACT)

    solid = part.part
    solid.label = "gearbox_motor_plate"
    return solid


if __name__ == "__main__":
    p12 = build_pinion_12t()
    g48 = build_driven_gear_48t()
    gp = build_gearbox_plate()
    print("Pinion 12T bbox:", p12.bounding_box())
    print("Driven 48T bbox:", g48.bounding_box())
    print("Gearbox Plate bbox:", gp.bounding_box())
