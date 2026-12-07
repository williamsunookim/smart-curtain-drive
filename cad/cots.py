"""
COTS Reference Models (v2.0 — CHR-GM25-370-ABHL + CF10-25 Yellow Springs + DRV8876 + Pinned ESP32 + 12V Terminal Block).

Models exact physical volumes of every off-the-shelf component to guarantee zero interference:
- CHR-GM25-370-ABHL 12V 350RPM (Ø25 x 58 mm incl. ABHL encoder shell, offset at X=+28.0, Z=+11.5)
- Unified 625ZZ Bearings x 6 (front & rear drive shaft, 2x pinch idler, 2x upper guide rollers)
- M5x45 mm Drive Shaft Bolt + M5x22 mm Idler Axle + 2x M5x25 mm Guide Bolts + M6x25 mm Tension Bolt
- 2x DeviceMart CoreCNT CF10-25 Yellow Die Springs (OD 10 mm, ID 5 mm, L 25 mm compressed)
- ESP32-DevKitC WITH SOLDERED HEADER PINS + Dupont Plug Envelope (55 x 28 x 26 mm!)
- DRV8876 Carrier (15.2 x 17.8 x 11 mm)
- Mini-360 / MP1584 12V->5V Buck (22 x 17 x 9 mm)
- Always-On 12V 2-Pin 5.08 mm Screw Terminal Block (KF301: 11 x 10 x 12 mm)
- Nominal 2.5 mm Dyneema Curtain Cord Loop (~210-deg wrap)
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
    Torus,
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
    """CHR-GM25-370-ABHL mounted against rear face of `gearbox_motor_plate` (Y = +28.8) at (motor_x, motor_z)."""
    m = p.motor
    y_face = p.gearbox_plate_y_back  # +28.8 mm
    mx, mz = p.motor_x, p.motor_z
    with BuildPart() as part:
        # Motor + Gearbox + ABHL plastic encoder shell (58 mm long -> Y = +28.8 to +86.8, 6 mm clear of rear cover +92.8!)
        with Locations((mx, y_face + m.body_len / 2.0, mz)):
            Cylinder(radius=m.body_dia / 2.0, height=m.body_len, rotation=(90, 0, 0))
        # Front centering boss inside gearbox_plate bore (Y = +28.8 down to +26.3)
        with Locations((mx, y_face - m.boss_len / 2.0, mz)):
            Cylinder(radius=m.boss_dia / 2.0, height=m.boss_len, rotation=(90, 0, 0))
        # Ø4 mm D-shaft extending forward through 12T Pinion (Y = +26.3 down to +14.3)
        with Locations((mx, y_face - m.boss_len - m.shaft_len / 2.0, mz)):
            Cylinder(radius=m.shaft_dia / 2.0, height=m.shaft_len, rotation=(90, 0, 0))
            flat_x = m.shaft_d_flat - m.shaft_dia / 2.0
            with Locations((flat_x + 1.0, 0, 0)):
                Box(2.0, m.shaft_len + 1.0, m.shaft_dia + 1.0, mode=Mode.SUBTRACT)
    solid = part.part
    solid.label = f"cots_motor_{p.motor_preset}"
    solid.color = Color(0.32, 0.36, 0.42)
    return solid


def build_cots_hardware(p: CurtainParams = DEFAULT_PARAMS) -> list[Solid]:
    """Unified 625ZZ bearings (x6), M5/M6 steel bolts, and CF10-25 yellow die springs."""
    items: list[Solid] = []

    # 1. Front & Rear 625ZZ Drive Shaft Bearings + M5x44 mm Drive Bolt
    b_front = _make_bearing(p.front_bearing_od, p.front_bearing_id, p.front_bearing_w).translate((0, -9.8, 0))
    b_front.label = "cots_bearing_625zz_drive_front"
    b_front.color = Color(0.75, 0.77, 0.80)
    items.append(b_front)

    b_rear = _make_bearing(p.front_bearing_od, p.front_bearing_id, p.front_bearing_w).translate((0, p.gearbox_plate_y_back - 1.0, 0))
    b_rear.label = "cots_bearing_625zz_drive_rear"
    b_rear.color = Color(0.75, 0.77, 0.80)
    items.append(b_rear)

    with BuildPart() as dbolt:
        # M5 drive shaft bolt spanning Y = -13.0 to +30.5 (43.5 mm)
        with Locations((0, 8.75, 0)):
            Cylinder(radius=2.5, height=43.5, rotation=(90, 0, 0))
    db = dbolt.part
    db.label = "cots_m5_drive_shaft_bolt"
    db.color = Color(0.35, 0.37, 0.40)
    items.append(db)

    # 2. Dual 625ZZ Pinch Idler Bearings + M5x21 mm Idler Axle
    zc = p.idler_z_nom
    for idx, y_off in enumerate((-3.1, 3.1)):
        b625 = _make_bearing(p.idler_bearing_od, p.idler_bearing_id, p.idler_bearing_w).translate((0, y_off, zc))
        b625.label = f"cots_bearing_625zz_idler_{idx+1}"
        b625.color = Color(0.75, 0.77, 0.80)
        items.append(b625)

    with BuildPart() as idler_bolt:
        with Locations((0, 0.4, zc)):
            Cylinder(radius=2.5, height=21.2, rotation=(90, 0, 0))
    ib = idler_bolt.part
    ib.label = "cots_m5_idler_axle"
    ib.color = Color(0.35, 0.37, 0.40)
    items.append(ib)

    # 3. Twin Upper Guide 625ZZ Rollers + M5x25 mm Bolts
    for idx, x_sign in enumerate((-1, 1)):
        gb = _make_bearing(p.guide_roller_od, 5.0, 5.0).translate((x_sign * p.guide_x, 0, p.guide_z))
        gb.label = f"cots_guide_625zz_{idx+1}"
        gb.color = Color(0.75, 0.77, 0.80)
        items.append(gb)

        with BuildPart() as gbolt:
            with Locations((x_sign * p.guide_x, 3.0, p.guide_z)):
                Cylinder(radius=2.5, height=25.0, rotation=(90, 0, 0))
        gbs = gbolt.part
        gbs.label = f"cots_m5_guide_bolt_{idx+1}"
        gbs.color = Color(0.35, 0.37, 0.40)
        items.append(gbs)

    # 4. Twin Parallel DeviceMart CF10-25 Yellow Die Springs (OD 10 mm, ID 5 mm!)
    z_spr_bot = -44.4
    z_spr_top = zc - 2.0
    spr_h = z_spr_top - z_spr_bot
    for idx, x_sign in enumerate((-1, 1)):
        with BuildPart() as spr:
            with Locations((x_sign * p.spring_x_offset, 0.1, (z_spr_bot + z_spr_top) / 2.0)):
                Cylinder(radius=p.spring_od / 2.0, height=spr_h)
                Cylinder(radius=p.spring_id / 2.0, height=spr_h + 1.0, mode=Mode.SUBTRACT)
        sp = spr.part
        sp.label = f"cots_spring_cf10_25_yellow_{idx+1}"
        sp.color = Color(0.96, 0.82, 0.12)  # Authentic CF10-25 yellow die spring!
        items.append(sp)

    # 5. Central M6x25 Tension Bolt
    with BuildPart() as m6:
        with Locations((0, 0.1, -56.8)):
            Cylinder(radius=3.0, height=15.0)
    m6s = m6.part
    m6s.label = "cots_m6_tension_bolt"
    m6s.color = Color(0.35, 0.37, 0.40)
    items.append(m6s)

    # 6. Rubber/Silicone O-Rings replacing TPU tires (ZERO TPU printing needed!)
    # 2x Drive Roller O-Rings (ID 20 mm x CS 3.1 mm stretched onto Ø21.8 mm groove root -> major R = 12.45 mm)
    r_drive_minor = p.drive_oring_cs / 2.0
    r_drive_major = p.drive_oring_root_dia / 2.0 + r_drive_minor + 0.08
    for idx, y_sign in enumerate((-1, 1)):
        tor = (
            Torus(major_radius=r_drive_major, minor_radius=r_drive_minor)
            .rotate(Axis.X, 90)
            .translate((0, y_sign * (p.drive_oring_spacing / 2.0), 0))
        )
        tor.label = f"cots_oring_drive_20x3mm_{idx+1}"
        tor.color = Color(0.14, 0.58, 0.72)  # High-grip silicone/NBR rubber O-ring
        items.append(tor)

    # 1x Idler Roller Central O-Ring (ID 18 mm x CS 3.1 mm stretched onto Ø18.8 mm root -> major R = 10.95 mm)
    r_idler_minor = p.idler_oring_cs / 2.0
    r_idler_major = p.idler_oring_root_dia / 2.0 + r_idler_minor + 0.08
    itor = (
        Torus(major_radius=r_idler_major, minor_radius=r_idler_minor)
        .rotate(Axis.X, 90)
        .translate((0, 0, zc))
    )
    itor.label = "cots_oring_idler_18x3mm"
    itor.color = Color(0.14, 0.58, 0.72)
    items.append(itor)

    return items


def build_cots_electronics(p: CurtainParams = DEFAULT_PARAMS) -> list[Solid]:
    """
    Exact volume envelopes for:
    - ESP32-DevKitC WITH soldered header pins + female Dupont plug clearance (55 x 28 x 26 mm!)
    - DRV8876 breakout carrier (15.2 x 17.8 x 11 mm)
    - Mini-360 / MP1584 12V->5V Buck (22 x 17 x 9 mm)
    - Always-on 12V 2-Pin 5.08 mm Screw Terminal Block (KF301: 11 x 10 x 12 mm)
    """
    items: list[Solid] = []

    # 1. ESP32-DevKitC PCB (55 x 28 x 4 mm) + Vertical Header Pins & Dupont Clearance Envelope (22 mm tall!)
    # Sits on 5 mm standoffs (Z = -54.8 + 5.0 = -49.8 -> total envelope Z = -49.8 to -23.8, 22.8 mm below motor!)
    esp_z_base = p.housing_bot_z + p.wall_struct + 5.0  # -49.8
    with BuildPart() as esp_pcb:
        with Locations((-8.0, 60.0, esp_z_base + 2.0)):
            Box(55.0, 28.0, 4.0)
    ep = esp_pcb.part
    ep.label = "cots_esp32_pcb"
    ep.color = Color(0.10, 0.42, 0.28)
    items.append(ep)

    # Two rows of soldered male header pins + female Dupont plug keepout zone (20 mm tall above PCB!)
    for idx, y_pin in enumerate((60.0 - 11.5, 60.0 + 11.5)):
        with BuildPart() as pins:
            with Locations((-8.0, y_pin, esp_z_base + 4.0 + 10.0)):
                Box(48.0, 3.0, 20.0)
        pn = pins.part
        pn.label = f"cots_esp32_soldered_pins_dupont_zone_{idx+1}"
        pn.color = Color(0.18, 0.20, 0.22)
        items.append(pn)

    # 2. DRV8876 Breakout Carrier on Upper-Left Shelf (Z_shelf_top = 4.3 mm)
    # 15.2 x 17.8 x 11 mm (incl. header pins & decoupling cap)
    z_shelf_top = 4.3
    with BuildPart() as drv:
        with Locations((-8.0, 56.0, z_shelf_top + 5.5)):
            Box(18.0, 16.0, 11.0)
    dr = drv.part
    dr.label = "cots_drv8876_driver"
    dr.color = Color(0.12, 0.26, 0.72)
    items.append(dr)

    # 3. Mini-360 / MP1584 12V->5V Buck Converter on Upper-Left Shelf (22 x 17 x 9 mm)
    with BuildPart() as buck:
        with Locations((-30.0, 56.0, z_shelf_top + 4.5)):
            Box(22.0, 17.0, 9.0)
    bk = buck.part
    bk.label = "cots_buck_12v_to_5v"
    bk.color = Color(0.14, 0.45, 0.62)
    items.append(bk)

    # 4. Always-On 12V 2-Pin 5.08 mm Screw Terminal Block (KF301: 11 x 10 x 12 mm)
    # Seated at rear edge of Upper-Left Shelf (X=-28, Z=11.5, Y=+85..+95 -> accessible directly through rear cover!)
    with BuildPart() as tb:
        with Locations((-28.0, 88.0, 11.5)):
            Box(11.0, 10.0, 12.0)
    tbs = tb.part
    tbs.label = "cots_12v_terminal_block_2pin"
    tbs.color = Color(0.12, 0.65, 0.30)  # Classic green KF301 terminal block
    items.append(tbs)

    return items


def build_cots_cord_loop(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """Nominal 2.5 mm Dyneema curtain cord loop (~210-deg wrap around Drive Roller)."""
    r_cord = p.cord_dia_nom / 2.0
    r_path = p.drive_root_radius + r_cord + 0.15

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
    solid.color = Color(0.95, 0.42, 0.12)
    return solid
