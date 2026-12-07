"""
COTS Reference Models (v2.3 — Complete Fasteners + 3D Routed Wiring Harness + All Electronics).

Models EVERY physical off-the-shelf component, bolt, nut, and wire harness for full DFMA
assembly, interference, and tool/finger-reach verification:
- CHR-GM25-370-ABHL 12V 350RPM (Ø25 x 58 mm incl. ABHL shell)
- Unified 625ZZ Bearings x 6
- ALL 27 Bolts & Nuts (with real heads, shanks, and hex/lock nuts!)
- 2x CF10-25 Yellow Die Springs + 3x Rubber O-Rings
- Pinned ESP32-DevKitC + Dupont plug keepout, DRV8876, Mini-360 Buck, KF301 12V 2-pin Terminal Block
- Complete 3D Routed Wiring Harness (12V, GND, 5V, DRV8876 signals, Motor M+/M-, Hall Encoder, external 12V)
- Nominal 2.5 mm Dyneema Curtain Cord Loop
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
    RegularPolygon,
    Solid,
    Torus,
    Vector,
    Wire,
    extrude,
    sweep,
)

from params import CurtainParams, DEFAULT_PARAMS


def _make_bearing(od: float, id_: float, width: float) -> Solid:
    with BuildPart() as b:
        Cylinder(radius=od / 2.0, height=width, rotation=(90, 0, 0))
        Cylinder(radius=id_ / 2.0, height=width + 1.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)
    return b.part


def _make_socket_bolt(
    dia: float,
    length: float,
    head_dia: float,
    head_h: float,
    axis: str = "Y",
    flip: bool = False,
) -> Solid:
    """Create a realistic socket-head cap bolt with head starting at local 0 and shank extending +axis."""
    sign = -1.0 if flip else 1.0
    with BuildPart() as b:
        # Head sits in [-head_h, 0] along local Z (or flipped), shank in [0, length]
        with Locations((0, 0, -sign * head_h / 2.0)):
            Cylinder(radius=head_dia / 2.0, height=head_h)
        with Locations((0, 0, sign * length / 2.0)):
            Cylinder(radius=dia / 2.0, height=length)
    s = b.part
    if axis == "Y":
        s = s.rotate(Axis.X, -90)  # local +Z -> world +Y
    elif axis == "X":
        s = s.rotate(Axis.Y, 90)
    return s


def _make_hex_nut(af: float, thick: float, bore_dia: float, axis: str = "Y") -> Solid:
    with BuildPart() as b:
        with BuildSketch(Plane.XY.offset(-thick / 2.0)):
            RegularPolygon(radius=af / 1.73205, side_count=6)
        extrude(amount=thick)
        Cylinder(radius=bore_dia / 2.0, height=thick + 1.0, mode=Mode.SUBTRACT)
    s = b.part
    if axis == "Y":
        s = s.rotate(Axis.X, -90)
    return s


def _sweep_wire(pts: list[tuple[float, float, float]], radius: float, label: str, color: Color) -> Solid:
    vecs = [Vector(*pt) for pt in pts]
    edge = Edge.make_spline(vecs)
    wire = Wire([edge])
    plane = Plane(origin=wire.position_at(0), z_dir=wire.tangent_at(0))
    with BuildPart() as part:
        with BuildSketch(plane):
            Circle(radius=radius)
        sweep(path=wire)
    s = part.part
    s.label = label
    s.color = color
    return s


def build_cots_motor(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    """CHR-GM25-370-ABHL mounted against rear face of `gearbox_motor_plate` (Y = +28.8) at (motor_x, motor_z)."""
    m = p.motor
    y_face = p.gearbox_plate_y_back  # +28.8 mm
    mx, mz = p.motor_x, p.motor_z
    with BuildPart() as part:
        # Motor + Gearbox + ABHL plastic encoder shell (58 mm long -> Y = +28.8..+86.8, 8.0 mm clear of rear cover!)
        with Locations((mx, y_face + m.body_len / 2.0, mz)):
            Cylinder(radius=m.body_dia / 2.0, height=m.body_len, rotation=(90, 0, 0))
        # Front centering boss inside gearbox_plate bore
        with Locations((mx, y_face - m.boss_len / 2.0, mz)):
            Cylinder(radius=m.boss_dia / 2.0, height=m.boss_len, rotation=(90, 0, 0))
        # Ø4 mm D-shaft extending forward through 12T Pinion
        with Locations((mx, y_face - m.boss_len - m.shaft_len / 2.0, mz)):
            Cylinder(radius=m.shaft_dia / 2.0, height=m.shaft_len, rotation=(90, 0, 0))
            flat_x = m.shaft_d_flat - m.shaft_dia / 2.0
            with Locations((flat_x + 1.0, 0, 0)):
                Box(2.0, m.shaft_len + 1.0, m.shaft_dia + 1.0, mode=Mode.SUBTRACT)
        # Bottom-facing 6-pin JST-PH encoder connector boss on ABHL plastic cap
        with Locations((mx, y_face + m.body_len - 8.0, mz - m.body_dia / 2.0 - 2.5)):
            Box(14.0, 7.0, 5.0)
    solid = part.part
    solid.label = f"cots_motor_{p.motor_preset}"
    solid.color = Color(0.32, 0.36, 0.42)
    return solid


def build_cots_hardware(p: CurtainParams = DEFAULT_PARAMS) -> list[Solid]:
    """Unified 625ZZ bearings (x6), ALL 27 bolts & nuts, CF10-25 yellow springs, and 3x rubber O-rings."""
    items: list[Solid] = []
    bolt_col = Color(0.28, 0.30, 0.34)
    nut_col = Color(0.68, 0.70, 0.74)

    # 1. Front & Rear 625ZZ Drive Shaft Bearings + M5x45 mm Drive Bolt + Rear M5 Locknut
    b_front = _make_bearing(p.front_bearing_od, p.front_bearing_id, p.front_bearing_w).translate((0, -9.8, 0))
    b_front.label = "cots_bearing_625zz_drive_front"
    b_front.color = Color(0.75, 0.77, 0.80)
    items.append(b_front)

    b_rear = _make_bearing(p.front_bearing_od, p.front_bearing_id, p.front_bearing_w).translate((0, p.gearbox_plate_y_back - 1.0, 0))
    b_rear.label = "cots_bearing_625zz_drive_rear"
    b_rear.color = Color(0.75, 0.77, 0.80)
    items.append(b_rear)

    # M5x45 bolt enters from front (-Y = -12.8 head, shank -> +32.2) + rear M5 locknut at Y = +32.5
    dbolt = _make_socket_bolt(5.0, 45.0, 8.5, 3.5, axis="Y").translate((0, -12.8, 0))
    dbolt.label = "cots_bolt_m5x45_drive_shaft"
    dbolt.color = bolt_col
    items.append(dbolt)

    dnut = _make_hex_nut(8.0, 4.5, 5.0, axis="Y").translate((0, 32.6, 0))
    dnut.label = "cots_nut_m5_drive_locknut"
    dnut.color = nut_col
    items.append(dnut)

    # 2. Dual 625ZZ Pinch Idler Bearings + M5x25 mm Idler Bolt + Captive M5 Nut
    zc = p.idler_z_nom
    for idx, y_off in enumerate((-3.1, 3.1)):
        b625 = _make_bearing(p.idler_bearing_od, p.idler_bearing_id, p.idler_bearing_w).translate((0, y_off, zc))
        b625.label = f"cots_bearing_625zz_idler_{idx+1}"
        b625.color = Color(0.75, 0.77, 0.80)
        items.append(b625)

    ibolt = _make_socket_bolt(5.0, 20.5, 8.2, 3.0, axis="Y").translate((0, -9.5, zc))
    ibolt.label = "cots_bolt_m5x25_idler_axle"
    ibolt.color = bolt_col
    items.append(ibolt)

    inut = _make_hex_nut(8.0, 3.8, 5.0, axis="Y").translate((0, 9.4, zc))
    inut.label = "cots_nut_m5_idler_captive"
    inut.color = nut_col
    items.append(inut)

    # 3. Twin Upper Guide 625ZZ Rollers + M5x25 mm Bolts + Flush Captive M5 Nuts in Bulkhead 1
    for idx, x_sign in enumerate((-1, 1)):
        gx = x_sign * p.guide_x
        gb = _make_bearing(p.guide_roller_od, 5.0, 5.0).translate((gx, 0, p.guide_z))
        gb.label = f"cots_guide_625zz_{idx+1}"
        gb.color = Color(0.75, 0.77, 0.80)
        items.append(gb)

        gbolt = _make_socket_bolt(5.0, 22.0, 8.0, 3.0, axis="Y").translate((gx, -6.5, p.guide_z))
        gbolt.label = f"cots_bolt_m5x25_guide_{idx+1}"
        gbolt.color = bolt_col
        items.append(gbolt)

        gnut = _make_hex_nut(8.0, 3.8, 5.0, axis="Y").translate((gx, 13.7, p.guide_z))
        gnut.label = f"cots_nut_m5_guide_captive_{idx+1}"
        gnut.color = nut_col
        items.append(gnut)

    # 4. 6x M3x6 Motor Mounting Bolts (front face of gearbox_motor_plate into motor!)
    for i in range(p.motor.mount_hole_count):
        ang = math.radians(i * (360.0 / p.motor.mount_hole_count))
        hx = p.motor_x + (p.motor.mount_bcd / 2.0) * math.cos(ang)
        hz = p.motor_z + (p.motor.mount_bcd / 2.0) * math.sin(ang)
        mb = _make_socket_bolt(3.0, 6.0, 5.5, 2.0, axis="Y").translate((hx, p.gearbox_plate_y_front, hz))
        mb.label = f"cots_bolt_m3x6_motor_{i+1}"
        mb.color = bolt_col
        items.append(mb)

    # 5. 4x M3x10 Gearbox Motor Plate Screws (inserted from rear bay at X = +/-30, clear of rear bosses!)
    for idx, (mx, mz) in enumerate(p.gearbox_plate_mount_holes):
        gb = _make_socket_bolt(3.0, 10.0, 5.5, 2.5, axis="Y", flip=True).translate((mx, p.gearbox_plate_y_back, mz))
        gb.label = f"cots_bolt_m3x10_gearbox_plate_{idx+1}"
        gb.color = bolt_col
        items.append(gb)

    # 6. 4x M4x16 Front Safety Cover Bolts (inserted from front face Y = -14.8 -> +1.2)
    for idx, (mx, mz) in enumerate(p.cover_mount_holes):
        fb = _make_socket_bolt(4.0, 16.0, 7.0, 3.0, axis="Y").translate((mx, -14.7, mz))
        fb.label = f"cots_bolt_m4x16_front_cover_{idx+1}"
        fb.color = bolt_col
        items.append(fb)

    # 7. 4x M3x10 Rear Electronics Cover Screws (inserted from rear Y = +98.8 -> +88.8)
    bay_w = p.housing_width - 2.0 * p.wall_struct
    bay_h = (p.housing_top_z - p.housing_bot_z) - 2.0 * p.wall_struct
    z_mid = (p.housing_top_z + p.housing_bot_z) / 2.0
    r_idx = 0
    for sx in (-1, 1):
        for sz in (-1, 1):
            r_idx += 1
            bx = sx * (bay_w / 2.0 - 4.0)
            bz = z_mid + sz * (bay_h / 2.0 - 4.0)
            rb = _make_socket_bolt(3.0, 10.0, 5.5, 1.8, axis="Y", flip=True).translate((bx, p.housing_y_back + p.rear_cover_thickness - 0.9, bz))
            rb.label = f"cots_bolt_m3x10_rear_cover_{r_idx}"
            rb.color = bolt_col
            items.append(rb)

    # 8. 4x M4x18 UPWARD Base-to-Housing Bolts (inserted straight UP from open bottom ballast bay!)
    for idx, (bx, by) in enumerate(p.base_mount_holes):
        bb = _make_socket_bolt(4.0, 18.0, 7.0, 3.5, axis="Z").translate((bx, by, p.housing_bot_z - 10.0))
        bb.label = f"cots_bolt_m4x18_base_upward_{idx+1}"
        bb.color = bolt_col
        items.append(bb)

    # 9. 4x M4x10 Base Lid Screws (inserted straight UP from bottom Z = -104)
    lid_w = p.base_width - 8.0
    lid_d = p.base_depth - 8.0
    z_bot = p.housing_bot_z - p.base_arch_height - p.base_ballast_height
    l_idx = 0
    for sx in (-1, 1):
        for sy in (-1, 1):
            l_idx += 1
            lx = sx * (lid_w / 2.0 - 3.0)
            ly = p.base_y_center + sy * (lid_d / 2.0 - 3.0)
            lb = _make_socket_bolt(4.0, 10.0, 6.8, 2.0, axis="Z").translate((lx, ly, z_bot + 1.5))
            lb.label = f"cots_bolt_m4x10_base_lid_{l_idx}"
            lb.color = bolt_col
            items.append(lb)

    # 10. Twin Parallel DeviceMart CF10-25 Yellow Die Springs (OD 10 mm, ID 5 mm)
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
        sp.color = Color(0.96, 0.82, 0.12)
        items.append(sp)

    # 11. Central M6x25 Tension Bolt + Captive M6 Hex Nut in Bottom Bridge
    with BuildPart() as m6:
        with Locations((0, 0.1, -56.8)):
            Cylinder(radius=3.0, height=15.0)
    m6s = m6.part
    m6s.label = "cots_bolt_m6x25_tension"
    m6s.color = bolt_col
    items.append(m6s)

    m6nut = _make_hex_nut(10.0, 4.6, 6.0, axis="Z").translate((0, 0.1, -53.5))
    m6nut.label = "cots_nut_m6_tension_captive"
    m6nut.color = nut_col
    items.append(m6nut)

    # 12. 3x Standard Rubber/Silicone O-Rings (Drive x2, Idler x1)
    r_drive_minor = p.drive_oring_cs / 2.0
    r_drive_major = p.drive_oring_root_dia / 2.0 + r_drive_minor + 0.08
    for idx, y_sign in enumerate((-1, 1)):
        tor = (
            Torus(major_radius=r_drive_major, minor_radius=r_drive_minor)
            .rotate(Axis.X, 90)
            .translate((0, y_sign * (p.drive_oring_spacing / 2.0), 0))
        )
        tor.label = f"cots_oring_drive_20x3mm_{idx+1}"
        tor.color = Color(0.14, 0.58, 0.72)
        items.append(tor)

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
    """ESP32 (pinned + Dupont zone), DRV8876, Mini-360 Buck, and KF301 12V 2-pin Terminal Block."""
    items: list[Solid] = []

    # 1. Pinned ESP32-DevKitC on lower bay standoffs (Z = -49.8..-25.8 -> 33.5 mm clear headroom below raised shelf!)
    esp_z_base = p.housing_bot_z + p.wall_struct + 5.0  # -49.8
    with BuildPart() as esp_pcb:
        with Locations((-8.0, 60.0, esp_z_base + 2.0)):
            Box(55.0, 28.0, 4.0)
    ep = esp_pcb.part
    ep.label = "cots_esp32_pcb"
    ep.color = Color(0.10, 0.42, 0.28)
    items.append(ep)

    for idx, y_pin in enumerate((60.0 - 11.5, 60.0 + 11.5)):
        with BuildPart() as pins:
            with Locations((-8.0, y_pin, esp_z_base + 4.0 + 10.0)):
                Box(48.0, 3.0, 20.0)
        pn = pins.part
        pn.label = f"cots_esp32_soldered_pins_dupont_zone_{idx+1}"
        pn.color = Color(0.18, 0.20, 0.22)
        items.append(pn)

    # 2. Upper-Left Shelf Electronics (Shelf top at Z = +10.3 mm!)
    z_shelf_top = 10.3
    with BuildPart() as drv:
        with Locations((-8.0, 56.0, z_shelf_top + 5.5)):
            Box(18.0, 16.0, 11.0)
    dr = drv.part
    dr.label = "cots_drv8876_driver"
    dr.color = Color(0.12, 0.26, 0.72)
    items.append(dr)

    with BuildPart() as buck:
        with Locations((-30.0, 56.0, z_shelf_top + 4.5)):
            Box(22.0, 17.0, 9.0)
    bk = buck.part
    bk.label = "cots_buck_12v_to_5v"
    bk.color = Color(0.14, 0.45, 0.62)
    items.append(bk)

    # KF301 12V 2-pin Screw Terminal Block flush at rear edge (X=-28, Z=+17.5, Y=+84..+94)
    # Screws face straight out +Y through Rear Cover cutout for direct screwdriver tightening!
    with BuildPart() as tb:
        with Locations((-28.0, 87.5, 17.5)):
            Box(11.0, 10.0, 12.0)
    tbs = tb.part
    tbs.label = "cots_12v_terminal_block_2pin"
    tbs.color = Color(0.12, 0.65, 0.30)
    items.append(tbs)

    return items


def build_cots_wiring(p: CurtainParams = DEFAULT_PARAMS) -> list[Solid]:
    """Complete 3D routed internal & external wiring harness for packaging & bend-radius verification."""
    wires: list[Solid] = []

    # 1. External 12V Power Input Pair (Red +12V, Black GND) exiting straight out KF301 rear window
    wires.append(_sweep_wire(
        [(-30.5, 92.5, 14.0), (-30.5, 104.0, 14.0), (-30.5, 114.0, 12.0)],
        1.1, "wire_ext_12v_pos_red", Color(0.88, 0.14, 0.14),
    ))
    wires.append(_sweep_wire(
        [(-25.5, 92.5, 14.0), (-25.5, 104.0, 14.0), (-25.5, 114.0, 12.0)],
        1.1, "wire_ext_12v_gnd_black", Color(0.12, 0.13, 0.15),
    ))

    # 2. Internal +12V Red Bus: KF301 -> Buck IN+ -> DRV8876 VIN
    wires.append(_sweep_wire(
        [(-30.5, 82.0, 16.0), (-32.0, 72.0, 16.0), (-32.0, 64.5, 15.0)],
        1.0, "wire_int_12v_to_buck", Color(0.88, 0.14, 0.14),
    ))
    wires.append(_sweep_wire(
        [(-30.5, 82.0, 18.0), (-20.0, 74.0, 21.0), (-11.0, 64.5, 17.0)],
        1.0, "wire_int_12v_to_drv8876", Color(0.88, 0.14, 0.14),
    ))

    # 3. Internal GND Black Bus: KF301 -> Buck -> through shelf wire slot -> ESP32 GND
    wires.append(_sweep_wire(
        [(-25.5, 82.0, 14.5), (-18.0, 70.0, 14.5), (-2.0, 46.0, 13.5), (1.0, 39.5, 9.0), (-6.0, 42.0, -10.0), (-18.0, 48.5, -25.0)],
        1.0, "wire_int_gnd_trunk", Color(0.12, 0.13, 0.15),
    ))

    # 4. Regulated 5.0V Orange Wire: Buck OUT+ -> through shelf wire slot -> ESP32 5V
    wires.append(_sweep_wire(
        [(-26.0, 47.0, 15.0), (-12.0, 43.0, 14.5), (-1.5, 39.5, 9.0), (-12.0, 42.0, -10.0), (-24.0, 48.5, -25.0)],
        0.85, "wire_int_5v_buck_to_esp32", Color(0.95, 0.55, 0.08),
    ))

    # 5. DRV8876 Control + IPROPI 5-Wire Signal Loom (Purple): DRV8876 -> shelf slot -> ESP32 Dupont header
    wires.append(_sweep_wire(
        [(-4.0, 48.0, 16.0), (2.5, 42.0, 14.0), (4.0, 39.5, 9.0), (2.0, 44.0, -10.0), (-4.0, 48.5, -25.0)],
        1.5, "wire_bundle_drv8876_signals_ipro", Color(0.55, 0.25, 0.85),
    ))

    # 6. Motor Power Pair (M+/M-, Teal): DRV8876 OUT1/OUT2 -> ABHL bottom JST-PH connector
    wires.append(_sweep_wire(
        [(1.0, 56.0, 16.5), (12.0, 62.0, 14.0), (14.0, 72.0, 2.0), (25.0, 78.0, -3.5)],
        1.25, "wire_motor_power_m_pos_neg", Color(0.08, 0.56, 0.52),
    ))

    # 7. Hall Encoder 4-Wire Ribbon (3.3V/GND/A/B, Sky-Blue): ABHL JST-PH -> ESP32 rear Dupont header
    wires.append(_sweep_wire(
        [(28.0, 78.0, -4.0), (26.0, 76.0, -16.0), (14.0, 74.0, -21.0), (6.0, 71.5, -25.0)],
        1.3, "wire_bundle_hall_encoder_4pin", Color(0.05, 0.55, 0.88),
    ))

    return wires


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
