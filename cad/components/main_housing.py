"""
Main Housing (Chassis) for the Universal Smart Curtain Drive Module.

Integrates:
1. Open-front roller & pinch-carriage bay (Y = -6.7 to +11.8) for tool-less, no-cut cord loading.
2. Twin precision vertical linear guide rail slots for the spring-loaded Pinch Carriage.
3. Twin rounded top cord entry/exit slots (7.5 mm wide, generous edge fillets -> zero Dyneema chafe).
4. Structural bulkhead (Y = +11.8 to +15.8) with parametric DC gearmotor faceplate mounting
   (JGA25-370 default or JGB37-520 heavy-duty) and integral upper guide roller standoff bosses.
5. Lower central M6 captive hex-nut bridge (Z = -58.0) for the single-knob pinch tension adjuster.
6. Compact rear motor + off-the-shelf electronics bay (Y = +15.8 to +75.8) with motor cradle,
   ESP32 + DRV8871 + INA219 + Buck Converter mounting standoffs, side USB-C access window,
   and 4x M4 bottom bosses for attaching the Weighted Floor Stand / Hanging Ballast Base.
"""

from __future__ import annotations

import math
from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Cylinder,
    Locations,
    Mode,
    Plane,
    PolarLocations,
    RegularPolygon,
    Solid,
    extrude,
)

from params import CurtainParams, DEFAULT_PARAMS


def build_main_housing(p: CurtainParams = DEFAULT_PARAMS) -> Solid:
    w = p.housing_width  # 86.0 mm (X in [-43, +43])
    z_top = p.housing_top_z  # +40.0
    z_bot = p.housing_bot_z  # -58.0
    h = z_top - z_bot  # 98.0 mm
    z_mid = (z_top + z_bot) / 2.0  # -9.0

    y_front = -p.cavity_depth / 2.0  # -6.7
    y_bh_front = p.bulkhead_y_front  # +11.8
    y_bh_back = p.bulkhead_y_back  # +15.8
    y_back = p.housing_y_back  # +75.8
    total_d = y_back - y_front  # 82.5 mm
    y_mid = (y_front + y_back) / 2.0

    wall = p.wall_struct  # 3.2 mm
    # Roller cavity width between main housing inner side walls
    # Pinch carriage body width = 52.0 mm + 2 * tol_slide (0.70) = 52.7 mm
    cav_x_w = p.carriage_width + 2.0 * p.tol_slide  # 52.7 mm (X in [-26.35, +26.35])
    # Side wall thickness in roller zone = (86 - 52.7) / 2 = 16.65 mm -> plenty of meat for guide slots & M4 cover inserts!
    rail_slot_depth = p.carriage_rail_depth + 0.3  # 3.8 mm deep vertical slot in side walls
    rail_slot_y_w = 6.2 + 2.0 * p.tol_slide  # 6.9 mm Y width (matches carriage tongue 6.2 mm)

    with BuildPart() as part:
        # 1. Outer solid block envelope
        with Locations((0, y_mid, z_mid)):
            Box(w, total_d, h)

        # 2. Carve Open-Front Roller & Carriage Cavity (Y = -6.7 to +11.8)
        # Spans Z from z_bot + 7.0 (-51.0, leaving a beefy 7.0 mm bottom tension bridge!) to z_top - 4.0 (+36.0)
        cav_z_bot = z_bot + 7.0  # -51.0
        cav_z_top = z_top - 4.5  # +35.5
        cav_h = cav_z_top - cav_z_bot
        cav_z_mid = (cav_z_top + cav_z_bot) / 2.0
        cav_d = y_bh_front - y_front  # 18.5 mm
        cav_y_mid = (y_front + y_bh_front) / 2.0

        # Upper roller zone slightly wider (X = +/- 30.5 mm for Z > -10) to clear upper guide rollers (at X=+/-19.5, R=8 -> 27.5 mm)
        with Locations((0, cav_y_mid - 0.5, 13.0)):
            Box(62.0, cav_d + 1.0, 45.0, mode=Mode.SUBTRACT)

        # Lower linear guide channel (X = +/- 26.35 mm) guiding the pinch carriage smoothly
        with Locations((0, cav_y_mid - 0.5, cav_z_mid)):
            Box(cav_x_w, cav_d + 1.0, cav_h, mode=Mode.SUBTRACT)

        # Vertical Linear Guide Rail Slots on Left & Right walls (matching carriage tongues)
        # Carriage tongues sit at Y = 0.1 (width 6.2), Z from -50 to -12
        slot_z_bot = cav_z_bot
        slot_z_top = -10.0
        slot_h = slot_z_top - slot_z_bot
        slot_z_mid = (slot_z_top + slot_z_bot) / 2.0
        for x_sign in (-1, 1):
            with Locations((x_sign * (cav_x_w / 2.0 + rail_slot_depth / 2.0 - 0.5), 0.1, slot_z_mid)):
                Box(rail_slot_depth + 1.0, rail_slot_y_w, slot_h, mode=Mode.SUBTRACT)

        # 3. Twin Top Cord Entry/Exit Fairlead Slots (open to front face Y = -6.7 so cord drops in uncut!)
        # Cord strands exit vertically near X = +/- (guide_x + guide_r - 2) ~ +/- 23 mm or +/- 14..28 mm!
        # Let's check exact tangent of cord going UP past upper guide roller (center X=19.5, R=8):
        # Outer side of guide roller is X = 19.5 + 8.0 = 27.5 mm? Wait: cord wraps UNDER drive roller (R=14),
        # comes UP on the OUTSIDE of drive roller (X = +/- 14 mm), curves INWARD slightly? No!
        # Wait: let's check wrap direction carefully!
        # If upper guide rollers are at X = +/- 19.5, Z = +23.0 (R = 8.0 mm):
        #   - Inner tangent of guide roller is at X = 19.5 - 8.0 = 11.5 mm!
        #   - Drive roller outer edge is at X = 14.0 mm!
        #   - So the cord goes: DOWN from ceiling at X = ±11.5 mm -> passes on the INNER side of the upper guide roller ->
        #     wraps > 180 deg (approx 210 deg!) around the OUTSIDE & BOTTOM of the Ø28 drive roller (pinched at 6 o'clock!) ->
        #     goes UP on the opposite INNER side of the other guide roller at X = ∓11.5 mm!
        #   - WAIT A SECOND! CHECK THAT!
        #     Let's verify clearance between guide roller (center 19.5, 23.0, R=8) and drive roller (0, 0, R=14):
        #     Center distance = sqrt(19.5^2 + 23^2) = 30.15 mm. Sum of radii = 14 + 8 = 22.0 mm -> 8.15 mm clear gap!
        #     So a 1-5 mm cord drops straight into that 8.15 mm gap between the Drive Roller and the Guide Roller,
        #     hugs the inner/lower surface of the Guide Roller (pushing the cord inward toward X = ±11 mm!),
        #     creating a true ~210° wrap around the Drive Roller, and exits straight UP through top slots centered at X = ±12.0 mm!
        #   - Let's make the top slots generous (width 9.0 mm: X from ±7.5 to ±16.5 mm, Y from -7.0 to +4.5 mm)
        #     so 1-5 mm cord runs dead-vertical with zero wall rubbing!
        for x_sign in (-1, 1):
            with Locations((x_sign * 12.0, -1.5, z_top - 2.5)):
                Box(9.0, 12.0, 8.0, mode=Mode.SUBTRACT)

        # 4. Carve Rear Motor & Electronics Bay (Y = +15.8 to +75.8)
        bay_w = w - 2.0 * wall  # 79.6 mm
        bay_h = h - 2.0 * wall  # 91.6 mm
        bay_d = y_back - y_bh_back  # 60.0 mm
        bay_y_mid = (y_bh_back + y_back) / 2.0
        with Locations((0, bay_y_mid + 0.5, z_mid)):
            Box(bay_w, bay_d + 1.0, bay_h, mode=Mode.SUBTRACT)

        # 5. Integral Upper Guide Roller Standoff Bosses on Front of Bulkhead (Y = +11.8 down to +2.8)
        # Supports 625ZZ bearings centered at Y = 0 (bearing spans Y = -2.5 to +2.5, 0.3 mm shim gap!)
        boss_len = y_bh_front - 2.7  # 9.1 mm
        boss_y_mid = (y_bh_front + 2.7) / 2.0
        for x_sign in (-1, 1):
            with Locations((x_sign * p.guide_x, boss_y_mid, p.guide_z)):
                Cylinder(radius=4.8, height=boss_len, rotation=(90, 0, 0), mode=Mode.ADD)
            # M5 through-hole through standoff + bulkhead
            with Locations((x_sign * p.guide_x, (y_bh_back + 2.7) / 2.0, p.guide_z)):
                Cylinder(
                    radius=(5.0 + p.tol_screw_clear) / 2.0,
                    height=boss_len + p.bulkhead_thickness + 2.0,
                    rotation=(90, 0, 0),
                    mode=Mode.SUBTRACT,
                )

        # 6. Parametric DC Gearmotor Faceplate Pattern in Bulkhead (centered at X=0, Z=0)
        bh_y_mid = (y_bh_front + y_bh_back) / 2.0
        # Center motor boss bore
        with Locations((0, bh_y_mid, 0)):
            Cylinder(
                radius=(p.motor.boss_dia + 0.5) / 2.0,
                height=p.bulkhead_thickness + 2.0,
                rotation=(90, 0, 0),
                mode=Mode.SUBTRACT,
            )
        # Mounting bolt circle (6x M3 on Ø17 mm BCD for JGA25-370)
        for i in range(p.motor.mount_hole_count):
            ang = math.radians(i * (360.0 / p.motor.mount_hole_count))
            hx = (p.motor.mount_bcd / 2.0) * math.cos(ang)
            hz = (p.motor.mount_bcd / 2.0) * math.sin(ang)
            with Locations((hx, bh_y_mid, hz)):
                Cylinder(
                    radius=(p.motor.mount_screw_dia + p.tol_screw_clear) / 2.0,
                    height=p.bulkhead_thickness + 2.0,
                    rotation=(90, 0, 0),
                    mode=Mode.SUBTRACT,
                )

        # 7. Rear Motor Support Cradle inside Electronics Bay (bridges cleanly across left/right bay walls!)
        cradle_y = y_bh_back + p.motor.body_len - 16.0  # Near rear of motor metal body, ahead of encoder
        motor_r = p.motor.body_dia / 2.0 + 0.35
        # Structural cross-bridge spanning full bay width (-bay_w/2 to +bay_w/2) right under motor
        with Locations((0, cradle_y, -motor_r - 2.5)):
            Box(bay_w, 5.5, 9.0, mode=Mode.ADD)
        with Locations((0, cradle_y, 0)):
            Cylinder(radius=motor_r, height=7.5, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # 8. Internal Electronics Mounting Shelf & Standoffs
        # Upper shelf at Z = +16.5 mm (above motor OD +12.5 mm) for DRV8871 + INA219 + Buck Converter
        shelf_y_mid = y_bh_back + 26.0
        with Locations((0, shelf_y_mid, 16.5)):
            Box(bay_w, 46.0, 2.6, mode=Mode.ADD)
        # Cable pass-through cutout at rear corner of upper shelf
        with Locations((28.0, y_bh_back + 44.0, 16.5)):
            Box(16.0, 10.0, 4.0, mode=Mode.SUBTRACT)

        # Lower ESP32 mounting rails/standoffs on bottom floor (Z = z_bot + wall = -54.8)
        for sx in (-25.0, 25.0):
            for sy in (y_bh_back + 14.0, y_bh_back + 46.0):
                with Locations((sx, sy, z_bot + wall + 3.0)):
                    Cylinder(radius=3.5, height=6.0, mode=Mode.ADD)
                with Locations((sx, sy, z_bot + wall + 3.5)):
                    Cylinder(radius=1.35, height=6.5, mode=Mode.SUBTRACT)  # M3 self-tap / heat-set

        # Side USB-C programming access window on +X wall aligned with lower ESP32 bay
        with Locations((w / 2.0, y_bh_back + 30.0, z_bot + 16.0)):
            Box(wall * 2.5, 16.0, 10.0, mode=Mode.SUBTRACT)

        # 9. Central M6 Tension Screw Through-Hole + Captive M6 Hex Nut Pocket in Bottom Bridge (Z = -58 to -51)
        with Locations((0, 0.1, z_bot + 3.5)):
            Cylinder(radius=(p.tension_screw_dia + 0.5) / 2.0, height=10.0, mode=Mode.SUBTRACT)
        # Captive M6 hex nut recessed into top face of bottom bridge (Z = -51 down to -55.8) so spring reaction pulls nut solidly into housing!
        with BuildSketch(Plane.XY.offset(cav_z_bot)):
            with Locations((0, 0.1)):
                RegularPolygon(radius=(10.0 + p.tol_nut_af) / 1.73205, side_count=6)
        extrude(amount=-5.0, mode=Mode.SUBTRACT)

        # 10. 4x M4 Front Cover Mounting Holes (M4 heat-set insert / self-tap bores on Y = -6.7 face)
        for mx, mz in p.cover_mount_holes:
            with Locations((mx, y_front + 5.5, mz)):
                Cylinder(radius=2.7, height=11.5, rotation=(90, 0, 0), mode=Mode.SUBTRACT)  # M4 brass heat-set insert (Ø5.4 mm)

        # 11. 4x M4 Rear Electronics Cover Mounting Bosses inside corners of rear bay (Y = +75.8)
        for sx in (-1, 1):
            for sz in (-1, 1):
                bx = sx * (bay_w / 2.0 - 4.0)
                bz = z_mid + sz * (bay_h / 2.0 - 4.0)
                with Locations((bx, y_back - 5.0, bz)):
                    Box(8.0, 10.0, 8.0, mode=Mode.ADD)
                with Locations((bx, y_back - 4.5, bz)):
                    Cylinder(radius=1.5, height=9.5, rotation=(90, 0, 0), mode=Mode.SUBTRACT)  # M3 rear cover screw

        # 12. 4x M4 Bottom Base-Attachment Holes (through bottom floor into Weighted Base)
        for bx, by in p.base_mount_holes:
            with Locations((bx, by, z_bot + wall / 2.0)):
                Cylinder(radius=(4.0 + p.tol_screw_clear) / 2.0, height=wall + 3.0, mode=Mode.SUBTRACT)

    solid = part.part
    solid.label = "main_housing"
    return solid


if __name__ == "__main__":
    h = build_main_housing()
    print("Main Housing bbox:", h.bounding_box())
