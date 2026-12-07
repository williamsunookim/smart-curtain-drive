"""
Single Source of Truth: Parametric Configuration for Universal Smart Curtain Drive Module.

All critical dimensions (cord diameter 1-5 mm, motor preset, roller geometry, spring specs,
ballast capacity, and FDM print clearances) are parameterized here. After measuring the
actual curtain cord diameter and pull force, adjust the top-level user parameters and re-run
`cad/build_assembly.py` to regenerate all STEP, STL, and 3MF files.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math


@dataclass
class MotorSpec:
    name: str
    body_dia: float          # mm
    body_len: float          # mm (gearbox + motor + rear encoder)
    boss_dia: float          # mm (front centering boss)
    boss_len: float          # mm
    shaft_dia: float         # mm
    shaft_d_flat: float      # mm (thickness across flat)
    shaft_len: float         # mm (protruding past boss)
    mount_bcd: float         # mm (mounting bolt circle diameter)
    mount_hole_count: int
    mount_screw_dia: float   # mm (M3 = 3.0)


MOTOR_PRESETS: dict[str, MotorSpec] = {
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
    "JGB37-520": MotorSpec(
        name="JGB37-520-12V-60RPM-Encoder",
        body_dia=37.0,
        body_len=64.0,
        boss_dia=12.0,
        boss_len=3.0,
        shaft_dia=6.0,
        shaft_d_flat=5.5,
        shaft_len=15.0,
        mount_bcd=31.0,
        mount_hole_count=6,
        mount_screw_dia=3.0,
    ),
}


@dataclass
class CurtainParams:
    # =========================================================================
    # 1. USER-TUNABLE TARGET PARAMETERS (adjust after real curtain measurement)
    # =========================================================================
    cord_dia_min: float = 1.0          # mm
    cord_dia_nom: float = 2.5          # mm (used for nominal assembly visualization)
    cord_dia_max: float = 5.0          # mm
    motor_preset: str = "JGA25-370"    # "JGA25-370" (default) or "JGB37-520" (heavy duty)
    target_pull_force_N: float = 25.0

    # =========================================================================
    # 2. FDM 3D PRINTING TOLERANCES & STRUCTURAL RULES
    # =========================================================================
    tol_slide: float = 0.35            # Per-side clearance for moving slide rails
    tol_fit: float = 0.20              # Press/snug fit clearance for printed parts
    tol_bearing: float = 0.15          # Bore oversize for 625ZZ / 608ZZ bearings
    tol_screw_clear: float = 0.35      # Through-hole clearance for M3/M4/M5/M6
    tol_nut_af: float = 0.30           # Captive hex nut across-flats clearance
    wall_struct: float = 3.2           # Structural wall thickness
    wall_cover: float = 2.6            # Cover wall thickness

    # =========================================================================
    # 3. DRIVE & PINCH IDLER ROLLERS (centered on Y = 0 plane)
    # =========================================================================
    roller_width: float = 12.0         # Axial width of rollers (Y = -6 to +6)
    cavity_depth: float = 13.4         # Roller bay axial clearance (Y = -6.7 to +6.7)

    # Drive roller (PETG hub + Shore 85A TPU / silicone tire)
    drive_od: float = 28.0             # Outer rim diameter
    drive_hub_od: float = 20.0         # Rigid PETG core OD
    drive_groove_depth: float = 1.5    # Shallow 120-deg elastomer V-cradle depth
    drive_groove_angle_deg: float = 120.0
    drive_outboard_shaft_dia: float = 8.0   # Mates into 608ZZ bearing in front cover
    drive_outboard_shaft_len: float = 6.5

    # Idler pinch roller (2x 625ZZ bearings + PETG hub + crowned Shore 85A TPU tire)
    idler_od: float = 24.0             # Outer tire diameter
    idler_hub_od: float = 19.6         # Rigid PETG hub OD over 16 mm 625ZZ bearing
    idler_crown_width: float = 5.2     # Narrower than 5.8 mm drive groove mouth -> zero rim crash at 1 mm cord!
    idler_bearing_id: float = 5.0      # 625ZZ ID (M5 bolt shaft)
    idler_bearing_od: float = 16.0     # 625ZZ OD
    idler_bearing_w: float = 5.0       # 625ZZ width (use 2 stacked = 10 mm)

    # Outboard front cover bearing for drive roller
    front_bearing_id: float = 8.0      # 608ZZ ID
    front_bearing_od: float = 22.0     # 608ZZ OD
    front_bearing_w: float = 7.0       # 608ZZ width

    # Upper cord deflector / guide rollers (625ZZ bearings on M5 posts)
    guide_x: float = 19.5              # +/- X position
    guide_z: float = 23.0              # +Z position above drive center
    guide_roller_od: float = 16.0      # 625ZZ OD (with optional 18 mm flange washer)

    # =========================================================================
    # 4. SPRING-LOADED LINEAR PINCH CARRIAGE
    # =========================================================================
    spring_od: float = 10.0            # SUS304 compression spring OD
    spring_free_len: float = 25.0      # Free length
    spring_x_offset: float = 19.5      # Twin parallel springs symmetric at +/- X
    spring_pocket_dia: float = 10.8    # Clearance pocket for OD 10 mm spring
    carriage_stroke: float = 8.0       # Total vertical travel (1 mm clamped to 5 mm drop-in)
    carriage_width: float = 52.0       # Width between main housing guide rails
    carriage_rail_depth: float = 3.5   # Tongue engagement into housing rail slots
    tension_screw_dia: float = 6.0     # Central M6 preload thumbscrew

    # =========================================================================
    # 5. MAIN HOUSING & ELECTRONICS BAY ENVELOPE
    # =========================================================================
    housing_width: float = 86.0        # Total X width (-43 to +43)
    housing_top_z: float = 40.0        # Top face Z
    housing_bot_z: float = -58.0       # Bottom face Z (main housing bottom)
    bulkhead_y_front: float = 11.8     # Rear face of roller & carriage cavity
    bulkhead_thickness: float = 4.0    # Structural motor mounting wall (to Y = +15.8)
    rear_bay_depth: float = 60.0       # Motor + electronics bay (Y = +15.8 to +75.8)
    front_cover_thickness: float = 11.5  # Y = -6.7 to -18.2 (holds 608ZZ bearing)
    rear_cover_thickness: float = 4.0  # Y = +75.8 to +79.8

    # =========================================================================
    # 6. WEIGHTED FLOOR STAND / HANGING BALLAST BASE
    # =========================================================================
    base_width: float = 124.0          # Wide anti-tip footprint in X
    base_depth: float = 96.0           # Footprint in Y (matches module depth)
    base_arch_height: float = 18.0     # Finger-access arch under M6 tension knob (Z = -76 to -58)
    base_ballast_height: float = 28.0  # Fillable weight / 3S 18650 battery bay (Z = -104 to -76)
    base_foot_dia: float = 16.0        # Silicone anti-slip foot pad recess diameter
    base_foot_depth: float = 1.5       # Recess depth

    # Derived properties
    @property
    def motor(self) -> MotorSpec:
        return MOTOR_PRESETS[self.motor_preset]

    @property
    def drive_root_radius(self) -> float:
        return self.drive_od / 2.0 - self.drive_groove_depth

    @property
    def idler_radius(self) -> float:
        return self.idler_od / 2.0

    def idler_z_for_cord(self, cord_dia: float, compression: float = 0.3) -> float:
        """Nominal Z coordinate of idler roller axis for a given cord diameter."""
        return -(self.drive_root_radius + self.idler_radius + cord_dia - compression)

    @property
    def idler_z_nom(self) -> float:
        return self.idler_z_for_cord(self.cord_dia_nom)

    @property
    def idler_z_min(self) -> float:
        """Highest (most closed) Z position of idler axis (1 mm cord clamped)."""
        return self.idler_z_for_cord(self.cord_dia_min, compression=0.4)

    @property
    def idler_z_max(self) -> float:
        """Lowest (most open) Z position of idler axis (5 mm drop-in loading)."""
        return self.idler_z_min - self.carriage_stroke

    @property
    def bulkhead_y_back(self) -> float:
        return self.bulkhead_y_front + self.bulkhead_thickness

    @property
    def housing_y_back(self) -> float:
        return self.bulkhead_y_back + self.rear_bay_depth

    @property
    def drive_groove_top_width(self) -> float:
        half_ang = math.radians(self.drive_groove_angle_deg / 2.0)
        return 2.0 * self.drive_groove_depth * math.tan(half_ang) + 0.6

    @property
    def cover_mount_holes(self) -> list[tuple[float, float]]:
        """4x M4 front cover mounting hole (X, Z) coordinates."""
        return [
            (-36.0, 32.0),
            (36.0, 32.0),
            (-36.0, -49.0),
            (36.0, -49.0),
        ]

    @property
    def base_mount_holes(self) -> list[tuple[float, float]]:
        """4x M4 base-to-housing mounting hole (X, Y) coordinates on Z = housing_bot_z."""
        return [
            (-34.0, 18.0),
            (34.0, 18.0),
            (-34.0, 62.0),
            (34.0, 62.0),
        ]


DEFAULT_PARAMS = CurtainParams()
