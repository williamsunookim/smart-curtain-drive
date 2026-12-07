"""
Single Source of Truth: Parametric Configuration for Universal Smart Curtain Drive Module (v2.0).

Tailored for User's Exact Hardware:
- Motor: CHR-GM25-370-ABHL (12V, 350 RPM, Hall Encoder + protective rear shell)
- External Reduction: 4:1 FDM-printed involute spur gear stage (12T -> 48T, m=1.0 -> 87.5 RPM, ~24 N cont)
- Springs: 2x DeviceMart CoreCNT Die Spring CF10-25 Yellow (OD 10mm, ID 5mm, L 25mm, k~3.7 N/mm)
- Motor Driver: DRV8876 breakout (15.2 x 17.8 mm, built-in IPROPI analog current sensing)
- Controller: ESP32-DevKitC WITH soldered header pins (generous 52 mm vertical bay height)
- 12V Input: Always-on 2-pin 5.08 mm Screw Terminal Block accessible at rear cover
- Bearings: Unified single bearing type — 625ZZ (5x16x5 mm) x 6 pcs (zero 608ZZ needed!)
"""

from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass
class MotorSpec:
    name: str
    body_dia: float          # mm
    body_len: float          # mm (gearbox + motor + ABHL protective encoder shell)
    boss_dia: float          # mm (front centering boss)
    boss_len: float          # mm
    shaft_dia: float         # mm
    shaft_d_flat: float      # mm (thickness across flat)
    shaft_len: float         # mm (protruding past boss)
    mount_bcd: float         # mm (mounting bolt circle diameter)
    mount_hole_count: int
    mount_screw_dia: float   # mm (M3 = 3.0)


MOTOR_PRESETS: dict[str, MotorSpec] = {
    "CHR-GM25-370-ABHL": MotorSpec(
        name="CHR-GM25-370-ABHL-12V-350RPM",
        body_dia=25.0,
        body_len=58.0,       # Includes rear ABHL protective plastic encoder shell
        boss_dia=7.0,
        boss_len=2.5,
        shaft_dia=4.0,
        shaft_d_flat=3.5,
        shaft_len=12.0,
        mount_bcd=17.0,
        mount_hole_count=6,
        mount_screw_dia=3.0,
    ),
    "JGA25-370": MotorSpec(
        name="JGA25-370-12V-77RPM-Encoder",
        body_dia=25.0,
        body_len=54.0,
        boss_dia=7.0,
        boss_len=2.5,
        shaft_dia=4.0,
        shaft_d_flat=3.5,
        shaft_len=12.0,
        mount_bcd=17.0,
        mount_hole_count=6,
        mount_screw_dia=3.0,
    ),
}


@dataclass
class CurtainParams:
    # =========================================================================
    # 1. USER-TUNABLE TARGET PARAMETERS
    # =========================================================================
    cord_dia_min: float = 1.0          # mm
    cord_dia_nom: float = 2.5          # mm
    cord_dia_max: float = 5.0          # mm
    motor_preset: str = "CHR-GM25-370-ABHL"
    target_pull_force_N: float = 25.0

    # =========================================================================
    # 2. FDM 3D PRINTING TOLERANCES & STRUCTURAL RULES
    # =========================================================================
    tol_slide: float = 0.35
    tol_fit: float = 0.20
    tol_bearing: float = 0.15
    tol_screw_clear: float = 0.35
    tol_nut_af: float = 0.30
    wall_struct: float = 3.2
    wall_cover: float = 2.6

    # =========================================================================
    # 3. DRIVE & PINCH IDLER ROLLERS (centered on Y = 0 plane)
    # =========================================================================
    roller_width: float = 12.0         # Y in [-6.0, +6.0]
    cavity_depth: float = 13.4         # Roller bay front clearance (Y = -6.7 to +6.7)

    # Drive roller (Single-piece PLA-CF hub + 2x standard ID 20mm x CS 3.0-3.5mm Rubber/Silicone O-Rings)
    drive_od: float = 28.0             # Effective outer diameter over seated O-rings
    drive_hub_od: float = 24.4         # Rigid PLA-CF outer shoulder OD (below O-ring crest)
    drive_oring_id: float = 20.0       # Standard metric O-ring ID (stretched onto Ø21.8 mm root)
    drive_oring_cs: float = 3.1        # Nominal O-ring cross-section (fits CS 3.0 or 3.5 mm!)
    drive_oring_root_dia: float = 21.8 # Groove bottom diameter (~9% stretch -> zero slip!)
    drive_oring_spacing: float = 4.2   # Center-to-center spacing of twin O-rings -> forms rubber V-valley!
    drive_groove_depth: float = 1.5    # Effective rubber valley depth between twin O-rings
    drive_groove_angle_deg: float = 120.0
    drive_hex_af: float = 10.0         # 10 mm hex shaft coupling connecting Drive Roller <-> 48T Gear
    drive_shaft_dia: float = 5.0       # M5x45 mm steel bolt riding in 2x 625ZZ bearings!

    # Idler pinch roller (Single-piece PLA-CF hub over 2x 625ZZ + 1x central ID 18mm x CS 3.0-3.5mm O-Ring)
    idler_od: float = 24.8             # Effective outer diameter over central O-ring
    idler_hub_od: float = 20.6         # Rigid PLA-CF body OD over 16 mm 625ZZ bearing
    idler_oring_id: float = 18.0       # Standard metric O-ring ID (stretched onto Ø18.8 mm root)
    idler_oring_cs: float = 3.1        # Central rubber O-ring nests cleanly into Drive Roller twin O-ring valley!
    idler_oring_root_dia: float = 18.8
    idler_crown_width: float = 3.6
    idler_bearing_id: float = 5.0      # Unified 625ZZ bearing (5x16x5 mm) everywhere!
    idler_bearing_od: float = 16.0
    idler_bearing_w: float = 5.0

    # Front & rear drive shaft bearings (unified 625ZZ -> single bearing SKU for whole build!)
    front_bearing_id: float = 5.0      # 625ZZ ID
    front_bearing_od: float = 16.0     # 625ZZ OD
    front_bearing_w: float = 5.0       # 625ZZ width

    # Upper cord deflector / guide rollers (625ZZ bearings on M5 bolts)
    guide_x: float = 19.5
    guide_z: float = 23.0
    guide_roller_od: float = 16.0

    # =========================================================================
    # 4. EXTERNAL 4:1 SPUR GEAR REDUCTION STAGE (350 RPM -> 87.5 RPM)
    # =========================================================================
    gear_module: float = 1.0           # mm (robust teeth for 0.4 mm FDM nozzle)
    gear_z_pinion: int = 12            # Pitch dia 12 mm, OD 14 mm (on motor 4 mm D-shaft)
    gear_z_driven: int = 48            # Pitch dia 48 mm, OD 50 mm (4.0:1 reduction!)
    gear_width: float = 7.0            # Axial face width
    gear_pressure_angle_deg: float = 20.0
    # Motor offset at exact center distance sqrt(28.0^2 + 11.5^2) = 30.27 mm (30.0 nominal + 0.27 mm FDM backlash!)
    motor_x: float = 28.0
    motor_z: float = 11.5

    # =========================================================================
    # 5. SPRING-LOADED LINEAR PINCH CARRIAGE (DeviceMart CF10-25 Yellow Die Springs)
    # =========================================================================
    spring_od: float = 10.0            # CF10-25 OD = 10.0 mm
    spring_id: float = 5.0             # CF10-25 ID = 5.0 mm
    spring_boss_dia: float = 4.4       # Locating boss OD inside 5.0 mm spring bore (0.3 mm/side clearance)
    spring_free_len: float = 25.0      # CF10-25 Free Length = 25.0 mm
    spring_x_offset: float = 19.5      # Twin parallel springs symmetric at +/- X
    spring_pocket_dia: float = 10.8
    carriage_stroke: float = 8.0
    carriage_width: float = 52.0
    carriage_rail_depth: float = 3.5
    tension_screw_dia: float = 6.0

    # =========================================================================
    # 6. MAIN HOUSING, GEARBOX BAY & ELECTRONICS BAY ENVELOPE
    # =========================================================================
    housing_width: float = 94.0        # X in [-47, +47] (clears offset motor + roomy electronics bay)
    housing_top_z: float = 40.0
    housing_bot_z: float = -58.0
    bulkhead_y_front: float = 11.8     # Rear wall of roller/carriage cavity
    bulkhead_thickness: float = 4.0    # Bulkhead 1: Y = +11.8 to +15.8 (separates cord from gears!)
    gear_bay_depth: float = 9.0        # Enclosed 4:1 gear chamber: Y = +15.8 to +24.8
    gearbox_plate_thickness: float = 4.0  # Removable motor plate: Y = +24.8 to +28.8
    rear_bay_depth: float = 66.0       # Electronics & 58 mm ABHL motor bay: Y = +28.8 to +94.8 (8 mm rear plug margin!)
    front_cover_thickness: float = 10.0  # Y = -6.7 to -16.7 (holds 625ZZ bearing cleanly)
    rear_cover_thickness: float = 4.0  # Y = +94.8 to +98.8

    # =========================================================================
    # 7. WEIGHTED FLOOR STAND / HANGING BALLAST BASE
    # =========================================================================
    base_width: float = 132.0          # Wide anti-tip footprint in X
    base_depth: float = 116.0          # Footprint in Y matching geared housing
    base_y_center: float = 43.0        # Y in [-15.0, +101.0]
    base_arch_height: float = 22.0     # Ergonomic 22 mm finger-access arch under M6 tension knob (Z = -80 to -58)
    base_ballast_height: float = 24.0  # Fillable weight / 3S 18650 bay (Z = -104 to -80 -> ~225 cm^3!)
    base_foot_dia: float = 16.0
    base_foot_depth: float = 1.5

    # Derived properties
    @property
    def motor(self) -> MotorSpec:
        return MOTOR_PRESETS[self.motor_preset]

    @property
    def gear_center_dist(self) -> float:
        return math.hypot(self.motor_x, self.motor_z)

    @property
    def gear_y_mid(self) -> float:
        return self.bulkhead_y_back + self.gear_bay_depth / 2.0  # +20.3

    @property
    def drive_root_radius(self) -> float:
        return self.drive_od / 2.0 - self.drive_groove_depth

    @property
    def idler_radius(self) -> float:
        return self.idler_od / 2.0

    def idler_z_for_cord(self, cord_dia: float, compression: float = 0.3) -> float:
        return -(self.drive_root_radius + self.idler_radius + cord_dia - compression)

    @property
    def idler_z_nom(self) -> float:
        return self.idler_z_for_cord(self.cord_dia_nom)

    @property
    def idler_z_min(self) -> float:
        return self.idler_z_for_cord(self.cord_dia_min, compression=0.4)

    @property
    def idler_z_max(self) -> float:
        return self.idler_z_min - self.carriage_stroke

    @property
    def bulkhead_y_back(self) -> float:
        return self.bulkhead_y_front + self.bulkhead_thickness  # +15.8

    @property
    def gearbox_plate_y_front(self) -> float:
        return self.bulkhead_y_back + self.gear_bay_depth  # +24.8

    @property
    def gearbox_plate_y_back(self) -> float:
        return self.gearbox_plate_y_front + self.gearbox_plate_thickness  # +28.8

    @property
    def housing_y_back(self) -> float:
        return self.gearbox_plate_y_back + self.rear_bay_depth  # +92.8

    @property
    def drive_groove_top_width(self) -> float:
        half_ang = math.radians(self.drive_groove_angle_deg / 2.0)
        return 2.0 * self.drive_groove_depth * math.tan(half_ang) + 0.6

    @property
    def cover_mount_holes(self) -> list[tuple[float, float]]:
        """4x M4 front cover mounting hole (X, Z) coordinates."""
        return [
            (-40.0, 32.0),
            (40.0, 32.0),
            (-40.0, -49.0),
            (40.0, -49.0),
        ]

    @property
    def gearbox_plate_mount_holes(self) -> list[tuple[float, float]]:
        """4x M3 gearbox_motor_plate screw (X, Z) coords — offset inward from rear-cover bosses for 100% straight screwdriver access!"""
        return [
            (-30.0, 32.0),
            (30.0, 32.0),
            (-30.0, -50.0),
            (30.0, -50.0),
        ]

    @property
    def base_mount_holes(self) -> list[tuple[float, float]]:
        """4x M4 upward base-to-housing bolts (X, Y) — inserted straight UP from open bottom ballast bay!"""
        return [
            (-37.0, 22.0),
            (37.0, 22.0),
            (-37.0, 78.0),
            (37.0, 78.0),
        ]


DEFAULT_PARAMS = CurtainParams()
