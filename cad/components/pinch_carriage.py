"""
Guided Spring-Loaded Pinch Mechanism:
1. Pinch Carriage (`pinch_carriage`): Slides vertically in Main Housing guide rails, carries M5 idler axle,
   and features twin symmetric Ø10.8 mm spring pockets nested beside the idler roller for compact height.
2. Spring Pressure Yoke (`spring_yoke`): Lower spring seat plate driven symmetrically by the central M6 thumbscrew.
3. Knurled M6 Tension Knob (`tension_knob`): Ergonomic press-fit thumb knob for standard M6 hex bolt head.

Coordinate Frame:
- Positioned at nominal assembly coordinates (idler centered at Z = p.idler_z_nom).
"""

from __future__ import annotations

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
    chamfer,
    extrude,
    fillet,
)

from params import CurtainParams, DEFAULT_PARAMS


def build_pinch_carriage(p: CurtainParams = DEFAULT_PARAMS, idler_z: float | None = None) -> Solid:
    """
    Build vertical-sliding pinch carriage positioned at `idler_z` (defaults to p.idler_z_nom).
    Sits inside the roller cavity rear half (Y = +6.3 to -6.3) with rear backing plate and
    twin side spring towers at X = +/- p.spring_x_offset.
    """
    zc = p.idler_z_nom if idler_z is None else idler_z

    # Carriage overall span in X: fits inside Main Housing rail gap with tol_slide clearance
    rail_span_x = p.carriage_width  # 52.0 mm main body width
    tongue_w = p.carriage_rail_depth - p.tol_slide  # 3.15 mm protruding tongue on each side
    car_h = 20.0  # Vertical block height (Z from zc - 10 to zc + 10)
    # Axial depth in Y: rear plate behind idler roller (Y = +6.5 to +11.5? Wait: bulkhead starts at +6.7!)
    # CRITICAL: Idler roller spans Y = -6.0 to +6.0. Bulkhead is at Y = +6.7!
    # Wait! To avoid hitting the bulkhead, the carriage's rear bridge sits BELOW the roller (Z < zc - 12.5)
    # and the side spring towers span Y = -6.0 to +6.0 beside the idler roller (|X| > 13.5 mm),
    # while a rear clevis boss holds the M5 bolt in a vertical slot machined into the bulkhead!
    # Let's check that:
    #   Roller radius = 12.0 mm -> spans X in [-12.0, +12.0], Z in [zc - 12.0, zc + 12.0], Y in [-6.0, +6.0].
    #   Side Spring Towers at X in [+/-13.2, +/-26.0], Y in [-6.0, +6.2], Z in [zc - 13.5, zc + 6.5].
    #   Wait: check clearance to Drive Roller (OD 28, R=14 at Z=0)!
    #   At zc = -25.2 (tightest 1 mm cord), tower top at zc + 6.5 = -18.7 mm -> Drive roller bottom is -14.0 mm -> 4.7 mm clearance!
    #   Rear Bridge connecting the two side towers runs along Y = +6.2 to +11.2 (INSIDE a matching recessed slide pocket on the front face of the bulkhead, OR keep the roller cavity deeper? Wait: bulkhead is 5.3 mm thick, so let's make the carriage U-shaped BELOW the idler roller at Z in [zc - 15.0, zc - 12.6]? That's only 2.4 mm — too thin!
    #   EVEN BETTER: Make the roller cavity Y = -6.5 to +11.5 (rear carriage backplate at Y = +6.5 to +11.0, and the Drive Roller has its rear 4.5 mm set-screw collar cleanly in Y = +6.0 to +10.5!), and start the motor bulkhead at Y = +11.5!
    # Let's verify Y-stack with bulkhead_y_front = 6.7 vs a clean clevis bridge:
    # Wait: if the carriage wraps around the idler roller cleanly with:
    #   - Left & Right Guide/Spring Blocks: X = +/-19.5 mm (width 13.0 mm -> spans |X| = 13.0 to 26.0 mm), Y = -6.0 to +6.2 mm (12.2 mm thick), Z = zc - 14.5 to zc + 5.5 mm (20.0 mm tall).
    #   - Lower Crossbar connecting Left & Right Blocks UNDER the idler roller: X = -26.0 to +26.0 mm, Y = -6.0 to +6.2 mm, Z = zc - 17.5 to zc - 13.0 mm (4.5 mm thick x 12.2 mm deep = huge stiffness!).
    #   - Center Axle Yoke/Tab? Wait: the M5 idler bolt goes along Y through the center of the idler roller (X=0, Z=zc)! What holds the M5 bolt in the carriage?!
    #   - A rigid **Rear Arm** at Y = +6.3 to +11.0 (recessed cleanly inside a 5.2 mm deep vertical pocket in the housing bulkhead — bulkhead thickness can be 9.0 mm below Z = -14 mm where the motor isn't! Look: the JGA25-370 motor OD is 25 mm -> Z = -12.5 to +12.5 mm! Below Z = -13.0 mm, the bulkhead has FULL SPACE behind Y = +6.7 mm!).
    #   - OH!! THAT IS BRILLIANT!! Look at the geometry:
    #     Motor occupies Z in [-12.5, +12.5].
    #     Idler axis is at Z = -25.2 to -33.2 mm — completely BELOW the motor!
    #     So the carriage's **Rear Axle Plate** sits cleanly at Y = +6.5 to +11.5 mm (thickness 5.0 mm!), holding the M5 axle bolt and captive M5 hex nut right at (0, +9.0, zc), sliding smoothly inside a dedicated vertical guide slot in the housing below the motor!

    body_y_front = -6.0
    body_y_back = 6.2
    body_y_mid = (body_y_front + body_y_back) / 2.0
    body_y_len = body_y_back - body_y_front  # 12.2 mm

    rear_plate_y_front = 6.2
    rear_plate_y_back = 11.4
    rear_plate_y_mid = (rear_plate_y_front + rear_plate_y_back) / 2.0
    rear_plate_thick = rear_plate_y_back - rear_plate_y_front  # 5.2 mm

    tower_x_inner = 13.2  # 1.2 mm radial clearance to Ø24 idler roller (R=12.0)
    tower_x_outer = rail_span_x / 2.0  # 26.0 mm
    tower_w = tower_x_outer - tower_x_inner  # 12.8 mm
    tower_x_mid = (tower_x_inner + tower_x_outer) / 2.0  # 19.6 mm
    tower_z_top = zc + 5.0
    tower_z_bot = zc - 15.0
    tower_h = tower_z_top - tower_z_bot  # 20.0 mm
    tower_z_mid = (tower_z_top + tower_z_bot) / 2.0

    with BuildPart() as part:
        # 1. Left & Right Spring/Guide Towers
        for x_sign in (-1, 1):
            with Locations((x_sign * tower_x_mid, body_y_mid, tower_z_mid)):
                Box(tower_w, body_y_len, tower_h)

            # Linear guide tongue protruding into Main Housing side guide slots
            with Locations((x_sign * (tower_x_outer + tongue_w / 2.0), body_y_mid, tower_z_mid)):
                Box(tongue_w, 6.2, tower_h)

        # 2. Lower Crossbar connecting left & right towers beneath the idler roller
        bar_z_top = zc - 12.8  # 0.8 mm clearance under Ø24 idler roller
        bar_z_bot = tower_z_bot  # zc - 15.0 -> wait, let's give 4.0 mm bar thickness:
        bar_z_bot_real = zc - 16.8
        with Locations((0, body_y_mid, (bar_z_top + bar_z_bot_real) / 2.0)):
            Box(rail_span_x, body_y_len, bar_z_top - bar_z_bot_real)

        # 3. Rear Axle Plate (connects both towers and holds the M5 idler shaft cleanly behind roller)
        # Spans Y = +6.2 to +11.4, X = -25.5 to +25.5, Z = zc - 16.8 to zc + 6.5
        rp_z_top = zc + 6.5
        rp_z_bot = bar_z_bot_real
        with Locations((0, rear_plate_y_mid, (rp_z_top + rp_z_bot) / 2.0)):
            Box(rail_span_x - 1.0, rear_plate_thick, rp_z_top - rp_z_bot)

        # Raised circular boss around M5 idler axle on rear plate (0.5 mm standoff shim for 625ZZ inner race!)
        with Locations((0, 6.2 - 0.25, zc)):
            Cylinder(radius=4.5, height=0.5, rotation=(90, 0, 0))

        # 4. Front Quick-Release Finger Pull Tab (at bottom of crossbar, protrudes slightly at -Y = -6.0 to -7.8?
        # Keep inside front cover Y = -6.7 so cover closes cleanly! Actually, user removes cover to pull tab!)
        with Locations((0, body_y_front - 0.3, bar_z_bot_real + 2.0)):
            Box(18.0, 0.8, 3.6)

        # 5. M5 Idler Axle through-hole in rear axle plate
        with Locations((0, rear_plate_y_mid, zc)):
            Cylinder(
                radius=(p.idler_bearing_id + p.tol_screw_clear) / 2.0,
                height=rear_plate_thick + 4.0,
                rotation=(90, 0, 0),
                mode=Mode.SUBTRACT,
            )

        # Captive M5 hex nut pocket on back face of rear axle plate
        with BuildSketch(Plane.XZ.offset(-rear_plate_y_back)):
            with Locations((0, zc)):
                RegularPolygon(radius=(8.0 + p.tol_nut_af) / 1.73205, side_count=6)
        extrude(amount=-4.0, mode=Mode.SUBTRACT)

        # 6. Twin Symmetric Spring Pockets in bottom of Left & Right Towers (at X = +/- spring_x_offset)
        # Pocket enters from bottom (tower_z_bot) up to zc + 2.0 (17 mm deep pocket for 25 mm spring!)
        pocket_depth = 15.0
        for x_sign in (-1, 1):
            with Locations((x_sign * p.spring_x_offset, body_y_mid, tower_z_bot + pocket_depth / 2.0 - 1.0)):
                Cylinder(radius=p.spring_pocket_dia / 2.0, height=pocket_depth + 2.0, mode=Mode.SUBTRACT)

    solid = part.part
    solid.label = "pinch_carriage"
    return solid


def build_spring_yoke(p: CurtainParams = DEFAULT_PARAMS, yoke_z: float = -47.2) -> Solid:
    """
    Symmetric Spring Pressure Yoke driven upward by the central M6 thumbscrew.
    Seats the bottom ends of both parallel Ø10 mm springs at X = +/- p.spring_x_offset.
    """
    y_mid = 0.1  # Matches carriage body_y_mid
    yoke_w = p.carriage_width - 1.2  # 50.8 mm (clear of housing walls)
    yoke_d = 11.8
    yoke_h = 5.5

    with BuildPart() as part:
        with Locations((0, y_mid, yoke_z)):
            Box(yoke_w, yoke_d, yoke_h)
        fillet(part.edges().filter_by(Axis.Z), radius=1.5)

        # Twin upward locating bosses (Ø4.4 mm, 4 mm tall) centering CF10-25 yellow die springs (ID 5.0 mm!)
        for x_sign in (-1, 1):
            with Locations((x_sign * p.spring_x_offset, y_mid, yoke_z + yoke_h / 2.0 + 2.0)):
                Cylinder(radius=p.spring_boss_dia / 2.0, height=4.0)

        # Central thrust dimple on underside for the tip of the M6 tension screw
        with Locations((0, y_mid, yoke_z - yoke_h / 2.0 + 1.0)):
            Cylinder(radius=3.4, height=2.2, mode=Mode.SUBTRACT)

    solid = part.part
    solid.label = "spring_yoke"
    return solid


def build_tension_knob(p: CurtainParams = DEFAULT_PARAMS, knob_z: float = -64.0) -> Solid:
    """
    Ergonomic knurled thumb knob press-fitted onto a standard M6 hex bolt head (10 mm AF).
    Sits in the open front-accessible arch below the housing bottom (Z = -58 mm).
    """
    y_mid = 0.1
    knob_r = 11.5
    knob_h = 9.0

    with BuildPart() as part:
        with Locations((0, y_mid, knob_z)):
            Cylinder(radius=knob_r, height=knob_h)

            # Comfort bevel on top and bottom edges of the thumb knob so fingers never feel a sharp edge!
            knob_rim_edges = [
                e for e in part.edges()
                if abs(e.center().Z - (knob_z + knob_h / 2.0)) < 0.2
                or abs(e.center().Z - (knob_z - knob_h / 2.0)) < 0.2
            ]
            if knob_rim_edges:
                chamfer(knob_rim_edges, length=1.2)

            # 12 ergonomic finger grip flutes around the perimeter
            with PolarLocations(radius=knob_r + 0.6, count=12):
                Cylinder(radius=1.8, height=knob_h + 1.0, mode=Mode.SUBTRACT)

            # M6 hex bolt head press-fit pocket (10.0 mm across flats)
            with BuildSketch(Plane.XY.offset(knob_z - knob_h / 2.0)):
                with Locations((0, y_mid)):
                    RegularPolygon(radius=(10.0 + 0.25) / 1.73205, side_count=6)
            extrude(amount=4.6, mode=Mode.SUBTRACT)

            # M6 shank through-hole
            Cylinder(radius=3.3, height=knob_h + 2.0, mode=Mode.SUBTRACT)

    solid = part.part
    solid.label = "tension_knob_m6"
    return solid


if __name__ == "__main__":
    c = build_pinch_carriage()
    y = build_spring_yoke()
    k = build_tension_knob()
    print("Carriage bbox:", c.bounding_box())
    print("Yoke bbox:", y.bounding_box())
    print("Knob bbox:", k.bounding_box())
