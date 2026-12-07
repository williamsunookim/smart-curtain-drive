"""
COTS (Commercial Off-The-Shelf) Reference Models for Assembly Visualization & Interference Checking.

Includes:
- JGA25-370 (or JGB37-520) DC Gearmotor + Boss + D-shaft
- 608ZZ Front Outboard Bearing (8x22x7 mm)
- 2x 625ZZ Pinch Idler Bearings (5x16x5 mm) + M5x25 mm Idler Bolt
- 2x 625ZZ Upper Guide Rollers (5x16x5 mm) + M5x25 mm Guide Bolts
- 2x SUS304 Compression Springs (OD 10 mm, compressed to nominal working height)
- M6x30 mm Central Tension Bolt
- ESP32-DevKitC, DRV8871 Motor Driver, INA219 Current Sensor, MP1584 Buck Converter
- Parametric Continuous Curtain Cord Loop (nominal 2.5 mm Dyneema path with ~210-deg wrap!)
"""

from __future__ import annotations

import math
from build123d import (
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Color,
    Cylinder,
    Edge,
    Locations,
    Mode,
    Plane,
    Solid,
    Vector,
    Wire,
    sweep,
)

from params import CurtainParams, DEFAULT_PARAMS


def _make_bearing(od: float, id_: float, width: float) -> Solid:
    with BuildPart() as b:
        Cylinder(radius=od / 2.0, height=width, rotation=(90, 0, 0))
        Cylinder(radius=id_ / 2.0, height=width + 1.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)
    return b.part


def build_cots_motor(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """JGA25-370 / JGB37-520 gearmotor mounted against bulkhead rear face (Y = p.bulkhead_y_back)."""
    m = p.motor
    y_face = p.bulkhead_y_back  # +15.8 mm
    with BuildPart() as part:
        # Motor + Gearbox + Hall Encoder cylindrical body extending toward +Y
        with Locations((0, y_face + m.body_len / 2.0, 0)):
            Cylinder(radius=m.body_dia / 2.0, height=m.body_len, rotation=(90, 0, 0))
        # Front centering boss extending toward -Y into bulkhead bore
        with Locations((0, y_face - m.boss_len / 2.0, 0)):
            Cylinder(radius=m.boss_dia / 2.0, height=m.boss_len, rotation=(90, 0, 0))
        # Output D-shaft extending forward into Drive Roller Hub
        with Locations((0, y_face - m.boss_len - m.shaft_len / 2.0, 0)):
            Cylinder(radius=m.shaft_dia / 2.0, height=m.shaft_len, rotation=(90, 0, 0))
            # Cut D-flat matching Drive Roller Hub bore key
            flat_x = m.shaft_d_flat - m.shaft_dia / 2.0
            with Locations((flat_x + 1.0, 0, 0)):
                Box(2.0, m.shaft_len + 1.0, m.shaft_dia + 1.0, mode=Mode.SUBTRACT)
    solid = part.part
    solid.label = f"cots_motor_{p.motor_preset}"
    solid.color = Color(0.55, 0.58, 0.62)
    return solid


def build_cots_hardware(p: CurtainParams = DEFAULT_PARAMS) -> list[Solid]:
    """Bearings, axles, twin compression springs, and M6 tension bolt."""
    items: list[Solid] = []

    # 1. Front 608ZZ Outboard Bearing at (0, -10.3, 0) inside Front Safety Cover
    b608 = _make_bearing(p.front_bearing_od, p.front_bearing_id, p.front_bearing_w).translate((0, -10.3, 0))
    b608.label = "cots_bearing_608zz_front"
    b608.color = Color(0.75, 0.77, 0.80)
    items.append(b608)

    # 2. Dual 625ZZ Pinch Idler Bearings at (0, +/-3.1, p.idler_z_nom) + M5x22 mm Bolt
    zc = p.idler_z_nom
    for idx, y_off in enumerate((-3.1, 3.1)):
        b625 = _make_bearing(p.idler_bearing_od, p.idler_bearing_id, p.idler_bearing_w).translate((0, y_off, zc))
        b625.label = f"cots_bearing_625zz_idler_{idx+1}"
        b625.color = Color(0.75, 0.77, 0.80)
        items.append(b625)

    with BuildPart() as idler_bolt:
        # Spans from Front Cover slot (Y=-10.2) through bearings to carriage rear plate (Y=+11.0, clear of bulkhead +11.8!)
        with Locations((0, 0.4, zc)):
            Cylinder(radius=2.5, height=21.2, rotation=(90, 0, 0))
    ib = idler_bolt.part
    ib.label = "cots_m5_idler_axle"
    ib.color = Color(0.35, 0.37, 0.40)
    items.append(ib)

    # 3. Twin Upper Guide 625ZZ Rollers at (+/- guide_x, 0, guide_z) + M5x25 mm Bolts
    for idx, x_sign in enumerate((-1, 1)):
        gb = _make_bearing(p.guide_roller_od, 5.0, 5.0).translate((x_sign * p.guide_x, 0, p.guide_z))
        gb.label = f"cots_guide_625zz_{idx+1}"
        gb.color = Color(0.75, 0.77, 0.80)
        items.append(gb)

        with BuildPart() as gbolt:
            with Locations((x_sign * p.guide_x, 3.0, p.guide_z)):
                Cylinder(radius=2.5, height=26.0, rotation=(90, 0, 0))
        gbs = gbolt.part
        gbs.label = f"cots_m5_guide_bolt_{idx+1}"
        gbs.color = Color(0.35, 0.37, 0.40)
        items.append(gbs)

    # 4. Twin Parallel SUS304 Compression Springs (simplified coil cylinder representation)
    # Sitting between Spring Yoke top (Z = -44.45) and Carriage Spring Pocket top (Z = zc - 2.0)
    z_spr_bot = -44.4
    z_spr_top = zc - 2.0
    spr_h = z_spr_top - z_spr_bot
    for idx, x_sign in enumerate((-1, 1)):
        with BuildPart() as spr:
            with Locations((x_sign * p.spring_x_offset, 0.1, (z_spr_bot + z_spr_top) / 2.0)):
                Cylinder(radius=p.spring_od / 2.0, height=spr_h)
                Cylinder(radius=p.spring_od / 2.0 - 1.2, height=spr_h + 1.0, mode=Mode.SUBTRACT)
        sp = spr.part
        sp.label = f"cots_spring_sus304_{idx+1}"
        sp.color = Color(0.82, 0.72, 0.30)
        items.append(sp)

    # 5. Central M6x25 Tension Bolt (from knob at Z=-64 up to yoke dimple at Z=-49.2)
    with BuildPart() as m6:
        with Locations((0, 0.1, -56.8)):
            Cylinder(radius=3.0, height=15.0)
    m6s = m6.part
    m6s.label = "cots_m6_tension_bolt"
    m6s.color = Color(0.35, 0.37, 0.40)
    items.append(m6s)

    return items


def build_cots_electronics(p: CurtainParams = DEFAULT_PARAMS) -> list[Solid]:
    """Off-the-shelf electronics modules inside the rear bay for packaging & clearance verification."""
    items: list[Solid] = []
    y_bh = p.bulkhead_y_back  # +15.8 mm

    # 1. ESP32-DevKitC on lower bay standoffs (55 x 28 x 12 mm)
    with BuildPart() as esp:
        with Locations((0, y_bh + 30.0, p.housing_bot_z + p.wall_struct + 10.5)):
            Box(55.0, 28.0, 9.0)
    es = esp.part
    es.label = "cots_esp32_devkit"
    es.color = Color(0.10, 0.42, 0.28)
    items.append(es)

    # 2. DRV8871 Motor Driver breakout on upper shelf (left side: 24 x 20 x 10 mm)
    with BuildPart() as drv:
        with Locations((-24.0, y_bh + 24.0, 16.5 + 1.3 + 5.0)):
            Box(24.0, 20.0, 10.0)
    dr = drv.part
    dr.label = "cots_drv8871_driver"
    dr.color = Color(0.12, 0.25, 0.65)
    items.append(dr)

    # 3. INA219 Current Sensor breakout on upper shelf (center: 25 x 22 x 10 mm)
    with BuildPart() as ina:
        with Locations((2.0, y_bh + 24.0, 16.5 + 1.3 + 5.0)):
            Box(25.0, 22.0, 10.0)
    ins = ina.part
    ins.label = "cots_ina219_current_sensor"
    ins.color = Color(0.12, 0.25, 0.65)
    items.append(ins)

    # 4. MP1584 / LM2596 12V->5V Buck Converter on upper shelf (right side: 22 x 17 x 10 mm)
    with BuildPart() as buck:
        with Locations((27.0, y_bh + 24.0, 16.5 + 1.3 + 5.0)):
            Box(20.0, 22.0, 10.0)
    bk = buck.part
    bk.label = "cots_buck_12v_to_5v"
    bk.color = Color(0.15, 0.35, 0.55)
    items.append(bk)

    return items


def build_cots_cord_loop(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """
    Visual representation of a nominal 2.5 mm Dyneema curtain cord loop routed through the
    upper guide rollers (~210-deg wrap around Drive Roller) and exiting cleanly out top slots.
    """
    r_cord = p.cord_dia_nom / 2.0
    r_path = p.drive_root_radius + r_cord + 0.15  # Nominal contact line in shallow V-cradle

    # Smooth 3D spline points in world XZ plane (Y = 0):
    # Enter vertically at X = -9.9 (clears guide roller inner edge at -11.5 mm with 0.35 mm visual gap),
    # wrap ~210 deg around Drive Roller, exit vertically at X = +9.9 to Z = +64.
    pts_3d = [
        Vector(-9.9, 0.0, 64.0),
        Vector(-9.9, 0.0, 38.0),
        Vector(-9.9, 0.0, 23.0),
        Vector(-11.2, 0.0, 14.0),
    ]
    n_arc = 20
    start_deg = 155.0
    end_deg = 385.0
    for i in range(n_arc + 1):
        ang = math.radians(start_deg + (end_deg - start_deg) * (i / n_arc))
        pts_3d.append(Vector(r_path * math.cos(ang), 0.0, r_path * math.sin(ang)))
    pts_3d.extend([
        Vector(11.2, 0.0, 14.0),
        Vector(9.9, 0.0, 23.0),
        Vector(9.9, 0.0, 38.0),
        Vector(9.9, 0.0, 64.0),
    ])

    edge = Edge.make_spline(pts_3d)
    wire = Wire([edge])
    start_plane = Plane(origin=wire.position_at(0), z_dir=wire.tangent_at(0))

    with BuildPart() as part:
        with BuildSketch(start_plane):
            Circle(radius=r_cord)
        sweep(path=wire)

    solid = part.part
    solid.label = "cots_dyneema_cord_loop"
    solid.color = Color(0.95, 0.42, 0.12)  # High-visibility orange cord for clear visual inspection
    return solid
