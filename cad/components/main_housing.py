"""
Main Housing (Chassis, v2.0 — 4:1 Geared + Pinned ESP32 + DRV8876 + 12V Terminal Block).

Integrates:
1. Open-front cord & pinch-carriage bay (Y = -6.7 to +11.8) completely isolated from gears.
2. Bulkhead 1 (Y = +11.8 to +15.8) with Ø13.5 mm clearance bore for the Drive Roller's 10 mm
   Hex Drive Sleeve and Ø6.5 mm relief dimple for the offset motor shaft tip.
3. Enclosed 4:1 Gearbox Chamber (Y = +15.8 to +24.8) housing the 48T Driven Gear & 12T Pinion,
   with 4 corner mounting bosses at Y = +24.8 seating the removable `gearbox_motor_plate`.
4. Spacious Rear Motor & Electronics Bay (Y = +28.8 to +92.8, 64 mm deep):
   - Upper-Right zone (X = +15.5..+40.5, Z = -1..+24): CHR-GM25-370-ABHL (58 mm long) + rear cradle.
   - Upper-Left shelf (X = -43.5..+11.5, Z = +4.0): DRV8876 + Mini-360 Buck + 12V 2-pin Screw Terminal Block.
   - Full-Width Lower Bay (X = -43.5..+43.5, Z = -54.8..-2.0 = 52.8 mm tall!): ESP32-DevKitC WITH
     soldered male pins & female Dupont plug clearance (pins facing UP for effortless wiring!), plus
     side USB-C programming window on -X wall.
"""

from __future__ import annotations

from build123d import (
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Cylinder,
    Locations,
    Mode,
    Plane,
    RegularPolygon,
    Solid,
    chamfer,
    extrude,
    fillet,
)

from params import CurtainParams, DEFAULT_PARAMS


def build_main_housing(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    w = p.housing_width  # 94.0 mm (X in [-47, +47])
    z_top = p.housing_top_z  # +40.0
    z_bot = p.housing_bot_z  # -58.0
    h = z_top - z_bot  # 98.0 mm
    z_mid = (z_top + z_bot) / 2.0  # -9.0

    y_front = -p.cavity_depth / 2.0  # -6.7
    y_bh_front = p.bulkhead_y_front  # +11.8
    y_bh_back = p.bulkhead_y_back  # +15.8
    y_gp_front = p.gearbox_plate_y_front  # +24.8
    y_gp_back = p.gearbox_plate_y_back  # +28.8
    y_back = p.housing_y_back  # +92.8
    total_d = y_back - y_front  # 99.5 mm
    y_mid = (y_front + y_back) / 2.0

    wall = p.wall_struct  # 3.2 mm
    cav_x_w = p.carriage_width + 2.0 * p.tol_slide  # 52.7 mm
    rail_slot_depth = p.carriage_rail_depth + 0.3  # 3.8 mm
    rail_slot_y_w = 6.2 + 2.0 * p.tol_slide  # 6.9 mm

    bay_w = w - 2.0 * wall  # 87.6 mm
    bay_h = h - 2.0 * wall  # 91.6 mm

    with BuildPart() as part:
        # 1. Outer solid block envelope with sleek continuous R5.0 longitudinal rounded-rectangle profile!
        with Locations((0, y_mid, z_mid)):
            Box(w, total_d, h)
        # Round all 4 outer front-to-back edges (along Axis.Y) -> seamless R5.0 silhouette with front & rear covers!
        fillet(part.edges().filter_by(Axis.Y), radius=5.0)

        # 2. Carve Open-Front Roller & Pinch Carriage Cavity (Y = -6.7 to +11.8)
        cav_z_bot = z_bot + 7.0  # -51.0 (7.0 mm bottom tension bridge)
        cav_z_top = z_top - 4.5  # +35.5
        cav_h = cav_z_top - cav_z_bot
        cav_z_mid = (cav_z_top + cav_z_bot) / 2.0
        cav_d = y_bh_front - y_front  # 18.5 mm
        cav_y_mid = (y_front + y_bh_front) / 2.0

        # Upper roller zone clearing twin upper guide rollers
        with Locations((0, cav_y_mid - 0.5, 13.0)):
            Box(64.0, cav_d + 1.0, 45.0, mode=Mode.SUBTRACT)

        # Lower linear guide channel guiding Pinch Carriage
        with Locations((0, cav_y_mid - 0.5, cav_z_mid)):
            Box(cav_x_w, cav_d + 1.0, cav_h, mode=Mode.SUBTRACT)

        # Vertical Linear Guide Rail Slots on Left & Right walls
        slot_z_bot = cav_z_bot
        slot_z_top = -10.0
        slot_h = slot_z_top - slot_z_bot
        slot_z_mid = (slot_z_top + slot_z_bot) / 2.0
        for x_sign in (-1, 1):
            with Locations((x_sign * (cav_x_w / 2.0 + rail_slot_depth / 2.0 - 0.5), 0.1, slot_z_mid)):
                Box(rail_slot_depth + 1.0, rail_slot_y_w, slot_h, mode=Mode.SUBTRACT)

        # 3. Twin Top Cord Entry/Exit Fairlead Slots (open to front face Y = -6.7 for no-cut loading!)
        # Generous rounded cord-entry flare on top so Dyneema cord & fingers never touch a sharp 90-deg edge!
        for x_sign in (-1, 1):
            with Locations((x_sign * 12.0, -1.5, z_top - 2.5)):
                Box(9.0, 12.0, 8.0, mode=Mode.SUBTRACT)
            # Smooth rounded funnel mouth at top exit (Z = z_top) along left/right inner edges
            for dx in (-4.5, 4.5):
                with Locations((x_sign * 12.0 + dx, -1.5, z_top - 0.6)):
                    Cylinder(radius=1.6, height=12.5, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # 4. Carve Unified Rear Gearbox + Motor + Electronics Bay (Y = +15.8 to +92.8)
        # Removable `gearbox_motor_plate` slides in from the rear and seats at Y = +24.8!
        rear_total_d = y_back - y_bh_back  # 77.0 mm
        rear_y_mid = (y_bh_back + y_back) / 2.0
        with Locations((0, rear_y_mid + 0.5, z_mid)):
            Box(bay_w, rear_total_d + 1.0, bay_h, mode=Mode.SUBTRACT)

        # 5. Bulkhead 1 Features (Y = +11.8 to +15.8)
        bh_y_mid = (y_bh_front + y_bh_back) / 2.0
        # Center clearance bore (Ø13.5 mm) for the Drive Roller's 10 mm Hex Drive Sleeve (OD ~11.6 mm)
        with Locations((0, bh_y_mid, 0)):
            Cylinder(radius=6.75, height=p.bulkhead_thickness + 2.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # Motor shaft tip relief pocket on rear face of Bulkhead 1 at (motor_x, motor_z)
        # Motor shaft reaches Y = +14.3 mm -> 2.5 mm deep relief pocket gives 1.0 mm clean air clearance!
        with Locations((p.motor_x, y_bh_back - 1.25 + 0.2, p.motor_z)):
            Cylinder(radius=3.5, height=2.9, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # Integral Upper Guide Roller Standoff Bosses on Front of Bulkhead 1 (Y = +11.8 down to +2.7)
        # Plus FLUSH Captive M5 Hex Nut Pockets on rear face of Bulkhead 1 -> 1-hand assembly from front, zero gear clash!
        boss_len = y_bh_front - 2.7  # 9.1 mm
        boss_y_mid = (y_bh_front + 2.7) / 2.0
        for x_sign in (-1, 1):
            gx = x_sign * p.guide_x
            with Locations((gx, boss_y_mid, p.guide_z)):
                Cylinder(radius=5.2, height=boss_len, rotation=(90, 0, 0), mode=Mode.ADD)
            # M5 through-hole through standoff + Bulkhead 1
            with Locations((gx, (y_bh_back + 2.7) / 2.0, p.guide_z)):
                Cylinder(
                    radius=(5.0 + p.tol_screw_clear) / 2.0,
                    height=boss_len + p.bulkhead_thickness + 2.0,
                    rotation=(90, 0, 0),
                    mode=Mode.SUBTRACT,
                )
            # Captive M5 hex nut pocket recessed 4.2 mm into rear of Bulkhead 1 (Y = +15.8 down to +11.6)
            with BuildSketch(Plane.XZ.offset(-y_bh_back)):
                with Locations((gx, p.guide_z)):
                    RegularPolygon(radius=(8.0 + p.tol_nut_af) / 1.73205, side_count=6)
            extrude(amount=-4.2, mode=Mode.SUBTRACT)

        # 6. 4x Standoff Bosses in Gearbox Bay (Y = +15.8..+24.8) aligned with `gearbox_plate_mount_holes`
        # Offset inward along X (+/-30.0) so a straight screwdriver from rear bay completely clears rear-cover corner bosses!
        for mx, mz in p.gearbox_plate_mount_holes:
            with Locations((mx, (y_bh_back + y_gp_front) / 2.0, mz)):
                Box(9.0, p.gear_bay_depth, 9.0, mode=Mode.ADD)
            with Locations((mx, y_gp_front - 4.0, mz)):
                Cylinder(radius=1.45, height=8.5, rotation=(90, 0, 0), mode=Mode.SUBTRACT)  # M3 screw

        # 7. Offset Rear Motor Support Cradle (supporting 58 mm CHR-GM25-370-ABHL at X=+28, Z=+11.5, Y=+70.8)
        cradle_y = y_gp_back + 42.0
        motor_r = p.motor.body_dia / 2.0 + 0.35
        with Locations((p.motor_x + 2.0, cradle_y, p.motor_z - motor_r - 2.5)):
            Box(28.0, 5.5, 9.0, mode=Mode.ADD)
        with Locations((p.motor_x, cradle_y, p.motor_z)):
            Cylinder(radius=motor_r, height=7.5, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # 8. Upper-Left Electronics Shelf raised to Z = +9.0 mm (bottom at +7.7 mm):
        #    -> Gives 100% unobstructed straight Ø12 mm socket wrench access to M5 drive shaft locknut at (0, +30.3, 0)!
        #    -> Gives 33.5 mm vertical hand/finger clearance above pinned ESP32 Dupont plugs!
        shelf_x_min = -bay_w / 2.0
        shelf_x_max = 11.0
        shelf_w = shelf_x_max - shelf_x_min  # 54.8 mm
        shelf_x_mid = (shelf_x_min + shelf_x_max) / 2.0  # -16.4 mm
        shelf_y_start = y_gp_back + 4.0  # +32.8
        shelf_y_end = y_back - 2.4  # +92.4 (clean 1.5 mm clearance to rear cover alignment lip!)
        shelf_d = shelf_y_end - shelf_y_start
        shelf_y_mid = (shelf_y_start + shelf_y_end) / 2.0
        with Locations((shelf_x_mid, shelf_y_mid, 9.0)):
            Box(shelf_w, shelf_d, 2.6, mode=Mode.ADD)
        # Wire pass-through slot at front-right corner of shelf down to ESP32 Dupont pins
        with Locations((2.0, shelf_y_start + 7.0, 9.0)):
            Box(12.0, 10.0, 4.0, mode=Mode.SUBTRACT)

        # 9. Spacious Full-Width Lower Bay for Pinned ESP32-DevKitC (52.8 mm vertical headroom!)
        # ESP32 mounted pins-UP on 4x 4 mm standoffs centered at X = -8.0, Y = +60.0
        for sx in (-33.0, 17.0):
            for sy in (47.0, 73.0):
                with Locations((sx, sy, z_bot + wall + 2.5)):
                    Cylinder(radius=3.5, height=5.0, mode=Mode.ADD)
                with Locations((sx, sy, z_bot + wall + 3.0)):
                    Cylinder(radius=1.35, height=5.5, mode=Mode.SUBTRACT)

        # Side USB-C programming window on -X wall aligned directly with ESP32 USB-C port (Z ~ -47, Y ~ 60)
        with Locations((-w / 2.0, 60.0, z_bot + 12.0)):
            Box(wall * 2.5, 16.0, 11.0, mode=Mode.SUBTRACT)

        # 10. Central M6 Tension Screw Bore + Captive M6 Hex Nut Pocket in Bottom Bridge (Z = -58..-51)
        with Locations((0, 0.1, z_bot + 3.5)):
            Cylinder(radius=(p.tension_screw_dia + 0.5) / 2.0, height=10.0, mode=Mode.SUBTRACT)
        with BuildSketch(Plane.XY.offset(cav_z_bot)):
            with Locations((0, 0.1)):
                RegularPolygon(radius=(10.0 + p.tol_nut_af) / 1.73205, side_count=6)
        extrude(amount=-5.0, mode=Mode.SUBTRACT)

        # 11. 4x M4 Front Cover Mounting Holes on Front Face (Y = -6.7)
        for mx, mz in p.cover_mount_holes:
            with Locations((mx, y_front + 5.5, mz)):
                Cylinder(radius=2.0, height=11.5, rotation=(90, 0, 0), mode=Mode.SUBTRACT)  # M4 tap/bolt

        # 12. 4x M3 Rear Electronics Cover Mounting Bosses inside corners of rear bay (Y = +92.8)
        for sx in (-1, 1):
            for sz in (-1, 1):
                bx = sx * (bay_w / 2.0 - 4.0)
                bz = z_mid + sz * (bay_h / 2.0 - 4.0)
                with Locations((bx, y_back - 5.0, bz)):
                    Box(8.0, 10.0, 8.0, mode=Mode.ADD)
                with Locations((bx, y_back - 4.5, bz)):
                    Cylinder(radius=1.45, height=9.5, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # 13. 4x M4 Bottom Base-Attachment Threaded Bosses (bolts enter UPWARD from open bottom ballast bay!)
        # Add reinforced internal M4 tap bosses (height 8 mm above floor) so M4x25 bolts enter smoothly from below!
        for bx, by in p.base_mount_holes:
            with Locations((bx, by, z_bot + wall + 2.5)):
                Cylinder(radius=4.5, height=5.0, mode=Mode.ADD)
            with Locations((bx, by, z_bot + 4.2)):
                Cylinder(radius=1.85, height=9.0, mode=Mode.SUBTRACT)  # M4 direct tap bore (8.5 mm thread engagement!)

    solid = part.part
    solid.label = "main_housing"
    return solid


if __name__ == "__main__":
    h = build_main_housing()
    print("Main Housing v2 bbox:", h.bounding_box())
