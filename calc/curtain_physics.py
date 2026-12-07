"""
Parametric Mechanical & Electromechanical Physics Calculator
for the Universal Smart Curtain Drive Module (범용 스마트 커튼 구동 모듈).

Computes:
1. Traction & pinch force for low-friction fiber cords (Dyneema / UHMWPE, 1-5 mm)
   under combined V-cradle elastomer pinch + partial capstan wrap.
2. Motor torque, RPM, linear curtain speed, and safety factors for JGA25-370 / JGB37-520.
3. Compression spring rate, preload travel, and thumbscrew pitch adjustment across 1-5 mm cords.
4. Anti-climb anchor weight (floor stand / counterweight) and anti-rotation stability.
5. Overcurrent stall protection thresholds (INA219 current sense).
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class DesignInputs:
    # Cord parameters
    cord_dia_min_mm: float = 1.0
    cord_dia_nom_mm: float = 2.5
    cord_dia_max_mm: float = 5.0
    # Friction of Dyneema / UHMWPE on Shore 85A textured TPU or Shore 60A silicone
    mu_dyneema_conservative: float = 0.25
    mu_dyneema_worst_case: float = 0.20
    mu_polyester_typical: float = 0.35

    # Roller & groove geometry
    drive_roller_od_mm: float = 28.0
    drive_groove_depth_mm: float = 1.5
    drive_groove_included_deg: float = 120.0  # Shallow 120-deg elastomer V-cradle
    idler_roller_od_mm: float = 22.0
    wrap_angle_deg: float = 210.0  # Total wrap via upper entry/exit deflector guides

    # Curtain operating loads
    pull_force_light_N: float = 8.0
    pull_force_nom_N: float = 15.0
    pull_force_design_N: float = 25.0
    pull_force_stall_limit_N: float = 38.0  # Max allowed before auto-stop protects rail/cord

    # Drive mechanics
    drivetrain_efficiency: float = 0.85
    safety_factor_torque: float = 1.5

    # Compression spring (DeviceMart CoreCNT Die Spring CF10-25 Yellow: OD 10mm, ID 5mm, L 25mm, k~3.7 N/mm)
    spring_rate_N_per_mm: float = 3.7
    spring_free_len_mm: float = 25.0
    spring_solid_len_mm: float = 13.5  # Max safe deflection ~45% (~11.5 mm)
    thumbscrew_pitch_mm: float = 1.0   # M6 x 1.0

    # Anchor / stability parameters
    base_half_width_mm: float = 66.0   # 132 mm wide anti-tip floor base
    base_friction_mu: float = 0.70  # Silicone anti-slip pads on wood/tile
    hanging_cg_offset_mm: float = 80.0  # CG below drive axis with counterweight pod
    hanging_guide_height_mm: float = 36.0


def effective_mu_v_cradle(mu: float, included_angle_deg: float, compliance_factor: float = 0.90) -> float:
    """
    Effective friction in a shallow elastomer V-cradle.
    Ideal rigid V-groove gives mu / sin(alpha). For soft elastomer cradling (120 deg),
    partial seating reduces pure wedging slightly, modeled by compliance_factor.
    """
    alpha_rad = math.radians(included_angle_deg / 2.0)
    return mu * compliance_factor / math.sin(alpha_rad)


def max_drive_force_N(
    pinch_force_N: float,
    slack_tension_N: float,
    mu_eff: float,
    wrap_angle_deg: float,
) -> tuple[float, float]:
    """
    Combined Capstan + Bottom Pinch Roller model:
    - Cord enters at slack side T2, wraps theta/2 to the bottom pinch nip,
      receives direct pinch traction delta_F = mu_eff * F_pinch, then wraps theta/2 to tight side T1.
    Returns (net_pull_force_N, tight_side_tension_T1_N).
    """
    half_theta = math.radians(wrap_angle_deg / 2.0)
    cap = math.exp(mu_eff * half_theta)
    t_mid_before_pinch = slack_tension_N * cap
    t_mid_after_pinch = t_mid_before_pinch + mu_eff * pinch_force_N
    t_tight = t_mid_after_pinch * cap
    net_pull = t_tight - slack_tension_N
    return net_pull, t_tight


def required_pinch_force_N(
    target_pull_N: float,
    slack_tension_N: float,
    mu_eff: float,
    wrap_angle_deg: float,
) -> float:
    """Solve for minimum pinch force F_N needed to transmit target_pull_N without slip."""
    half_theta = math.radians(wrap_angle_deg / 2.0)
    cap = math.exp(mu_eff * half_theta)
    t_tight_req = target_pull_N + slack_tension_N
    t_mid_req = t_tight_req / cap
    t_from_slack = slack_tension_N * cap
    deficit = max(0.0, t_mid_req - t_from_slack)
    return deficit / mu_eff


def run_calculations(inp: DesignInputs) -> dict:
    mu_eff_cons = effective_mu_v_cradle(inp.mu_dyneema_conservative, inp.drive_groove_included_deg)
    mu_eff_worst = effective_mu_v_cradle(inp.mu_dyneema_worst_case, inp.drive_groove_included_deg)
    mu_eff_poly = effective_mu_v_cradle(inp.mu_polyester_typical, inp.drive_groove_included_deg)

    # Effective pitch radii for 1mm, 2.5mm, 5mm cords
    r_root = inp.drive_roller_od_mm / 2.0 - inp.drive_groove_depth_mm  # 12.5 mm
    cord_cases = {}
    for label, d in [
        ("min_1mm", inp.cord_dia_min_mm),
        ("nom_2.5mm", inp.cord_dia_nom_mm),
        ("max_5mm", inp.cord_dia_max_mm),
    ]:
        r_eff_mm = r_root + 0.5 * d  # 13.0 mm to 15.0 mm
        r_eff_m = r_eff_mm / 1000.0
        tau_nom_Nm = inp.pull_force_nom_N * r_eff_m / inp.drivetrain_efficiency
        tau_design_Nm = inp.pull_force_design_N * r_eff_m / inp.drivetrain_efficiency
        tau_req_sf_Nm = tau_design_Nm * inp.safety_factor_torque
        tau_stall_cap_Nm = inp.pull_force_stall_limit_N * r_eff_m / inp.drivetrain_efficiency
        cord_cases[label] = {
            "cord_dia_mm": d,
            "effective_radius_mm": round(r_eff_mm, 2),
            "circumference_mm": round(2 * math.pi * r_eff_mm, 2),
            "torque_nom_15N_Nm": round(tau_nom_Nm, 3),
            "torque_design_25N_Nm": round(tau_design_Nm, 3),
            "torque_design_25N_kgfcm": round(tau_design_Nm * 10.1972, 2),
            "torque_with_SF1.5_Nm": round(tau_req_sf_Nm, 3),
            "torque_with_SF1.5_kgfcm": round(tau_req_sf_Nm * 10.1972, 2),
            "torque_stall_limit_38N_Nm": round(tau_stall_cap_Nm, 3),
        }

    # Pinch force analysis across operating modes
    # Mode A: Loop U-turn with 210 deg wrap & modest slack tension T2 = 4 N
    # Mode B: Worst-case zero slack tension (T2 = 1 N) with 210 deg wrap
    # Mode C: Straight single-strand pass-through (0 deg wrap, T2 = 0 N) for light curtains
    pinch_analysis = {}
    for case_name, target_f, t2, wrap, mu_e in [
        ("dyneema_nom_15N_loop", inp.pull_force_nom_N, 4.0, inp.wrap_angle_deg, mu_eff_cons),
        ("dyneema_design_25N_loop", inp.pull_force_design_N, 4.0, inp.wrap_angle_deg, mu_eff_cons),
        ("dyneema_worst_25N_loop", inp.pull_force_design_N, 4.0, inp.wrap_angle_deg, mu_eff_worst),
        ("dyneema_low_slack_25N", inp.pull_force_design_N, 1.5, inp.wrap_angle_deg, mu_eff_cons),
        ("polyester_design_25N_loop", inp.pull_force_design_N, 4.0, inp.wrap_angle_deg, mu_eff_poly),
        ("single_strand_10N_no_wrap", 10.0, 0.0, 0.0, mu_eff_cons),
    ]:
        f_pinch_req = required_pinch_force_N(target_f, t2, mu_e, wrap)
        # Check traction at nominal 35 N spring pinch force
        net_at_35N, t1_at_35N = max_drive_force_N(35.0, t2, mu_e, wrap)
        pinch_analysis[case_name] = {
            "target_pull_N": target_f,
            "slack_T2_N": t2,
            "wrap_deg": wrap,
            "mu_eff": round(mu_e, 3),
            "required_pinch_force_N": round(f_pinch_req, 1),
            "spring_compression_mm": round(f_pinch_req / inp.spring_rate_N_per_mm, 2),
            "thumbscrew_turns_M5": round((f_pinch_req / inp.spring_rate_N_per_mm) / inp.thumbscrew_pitch_mm, 1),
            "max_pull_at_35N_pinch_N": round(net_at_35N, 1),
            "tight_tension_at_35N_N": round(t1_at_35N, 1),
        }

    # Spring & carriage travel envelope
    # Max force available from spring (before solid height with 2 mm margin)
    usable_spring_stroke_mm = inp.spring_free_len_mm - inp.spring_solid_len_mm - 2.0  # 11.5 mm
    # Notice: we can also use 2 parallel springs (2 x 3.2 = 6.4 N/mm) if heavy pinch is needed!
    single_spring_max_N = usable_spring_stroke_mm * inp.spring_rate_N_per_mm
    dual_spring_max_N = usable_spring_stroke_mm * (2 * inp.spring_rate_N_per_mm)

    # Motor candidates comparison (12 V DC metal gearmotors)
    motors = [
        {
            "model": "CHR-GM25-370-ABHL (12V, 350 RPM) + 4:1 Printed Gear Stage [ACTIVE DESIGN]",
            "diameter_mm": 25.0,
            "length_mm": 58.0,
            "shaft_dia_mm": 4.0,
            "rated_rpm": 87.5,         # 350 RPM / 4.0 external gear reduction
            "rated_torque_Nm": 0.39,   # 0.11 Nm * 4.0 * 0.88 gear efficiency
            "stall_torque_Nm": 1.83,   # 0.52 Nm * 4.0 * 0.88 gear efficiency
            "no_load_current_A": 0.12,
            "rated_current_A": 0.65,
            "stall_current_A": 1.85,
            "encoder_ppr_output": 11 * 21.3 * 4.0,  # ~937 PPR per drive roller rev!
        },
        {
            "model": "JGA25-370 (12V, 77 RPM, Direct Drive Option)",
            "diameter_mm": 25.0,
            "length_mm": 54.0,
            "shaft_dia_mm": 4.0,
            "rated_rpm": 77,
            "rated_torque_Nm": 0.48,
            "stall_torque_Nm": 1.80,
            "no_load_current_A": 0.10,
            "rated_current_A": 0.65,
            "stall_current_A": 1.80,
            "encoder_ppr_output": 11 * 78,
        },
        {
            "model": "JGB37-520 (12V, 60 RPM, Heavy Duty Optional)",
            "diameter_mm": 37.0,
            "length_mm": 64.0,
            "shaft_dia_mm": 6.0,
            "rated_rpm": 60,
            "rated_torque_Nm": 1.25,
            "stall_torque_Nm": 3.50,
            "no_load_current_A": 0.15,
            "rated_current_A": 1.00,
            "stall_current_A": 3.20,
            "encoder_ppr_output": 11 * 100,
        },
    ]

    r_nom_m = (r_root + 0.5 * inp.cord_dia_nom_mm) / 1000.0  # 13.75 mm
    for m in motors:
        v_mps = (m["rated_rpm"] / 60.0) * (2 * math.pi * r_nom_m)
        max_cont_pull_N = (m["rated_torque_Nm"] * inp.drivetrain_efficiency) / r_nom_m
        max_peak_pull_N = (m["stall_torque_Nm"] * inp.drivetrain_efficiency) / r_nom_m
        # Linear interpolation of current at stall cutoff force (38 N)
        tau_at_cutoff = (inp.pull_force_stall_limit_N * r_nom_m) / inp.drivetrain_efficiency
        frac = min(1.0, tau_at_cutoff / m["stall_torque_Nm"])
        i_cutoff_A = m["no_load_current_A"] + frac * (m["stall_current_A"] - m["no_load_current_A"])
        m["linear_speed_mm_per_s"] = round(v_mps * 1000.0, 1)
        m["time_for_2.5m_curtain_s"] = round(2.5 / v_mps, 1)
        m["continuous_pull_capacity_N"] = round(max_cont_pull_N, 1)
        m["peak_stall_pull_N"] = round(max_peak_pull_N, 1)
        m["ina219_cutoff_current_A"] = round(i_cutoff_A, 2)
        m["encoder_resolution_mm_per_count"] = round((2 * math.pi * (r_nom_m * 1000.0)) / m["encoder_ppr_output"], 3)

    # Anti-climb weight & rotational stability analysis
    g = 9.81
    stability = {}
    for label, f_pull in [("light_8N", 8.0), ("nom_15N", 15.0), ("heavy_25N", 25.0)]:
        t2_min = 3.0
        w_min_N = f_pull + 2 * t2_min  # Vertical non-lifting condition W >= T1 + T2 = F + 2*T2
        mass_min_kg = w_min_N / g
        tau_react_Nm = f_pull * r_nom_m
        # Floor base anti-tip margin (assuming anchor weight = w_min_N * 1.2)
        w_used_N = w_min_N * 1.2
        tau_tip_cap_Nm = w_used_N * (inp.base_half_width_mm / 1000.0)
        # Hanging counterweight tilt angle if unrestrained by upper guides
        sin_phi = min(1.0, tau_react_Nm / (w_used_N * (inp.hanging_cg_offset_mm / 1000.0)))
        tilt_deg_unrestrained = math.degrees(math.asin(sin_phi))
        # Side force on upper fairlead guides (at 36 mm above drive axis) to hold tilt = 0 deg
        guide_side_force_N = tau_react_Nm / (inp.hanging_guide_height_mm / 1000.0)
        stability[label] = {
            "pull_force_N": f_pull,
            "min_anchor_weight_N": round(w_min_N, 1),
            "min_anchor_mass_kg": round(mass_min_kg, 2),
            "reaction_torque_Nm": round(tau_react_Nm, 3),
            "floor_base_tipping_capacity_Nm": round(tau_tip_cap_Nm, 3),
            "floor_tip_safety_factor": round(tau_tip_cap_Nm / tau_react_Nm, 2),
            "hanging_tilt_unrestrained_deg": round(tilt_deg_unrestrained, 1),
            "upper_guide_stabilizing_force_N": round(guide_side_force_N, 1),
        }

    # Cord contact pressure check (ensure Dyneema/fiber cord is not crushed or abraded)
    # Soft TPU/Silicone contact patch length ~ 6 mm along arc, width ~ cord_dia
    contact_checks = {}
    for d in [1.0, 2.5, 5.0]:
        area_mm2 = d * 6.0
        p_MPa = 35.0 / area_mm2  # at 35 N nominal pinch
        contact_checks[f"{d}mm_cord"] = {
            "contact_area_est_mm2": round(area_mm2, 1),
            "contact_pressure_at_35N_MPa": round(p_MPa, 2),
            "dyneema_compressive_safe_MPa": 40.0,
            "safe": p_MPa < 15.0,
        }

    return {
        "inputs": asdict(inp),
        "effective_friction": {
            "dyneema_conservative_mu_eff": round(mu_eff_cons, 3),
            "dyneema_worst_case_mu_eff": round(mu_eff_worst, 3),
            "polyester_typical_mu_eff": round(mu_eff_poly, 3),
        },
        "cord_diameter_torque_envelope": cord_cases,
        "pinch_and_traction_analysis": pinch_analysis,
        "spring_sizing": {
            "spring_spec": "DeviceMart CoreCNT Die Spring CF10-25 Yellow (OD 10mm, ID 5mm, Free Length 25mm, k~3.7 N/mm; Dual parallel k_eff~7.4 N/mm)",
            "usable_stroke_mm": round(usable_spring_stroke_mm, 1),
            "single_spring_max_force_N": round(single_spring_max_N, 1),
            "dual_spring_max_force_N": round(dual_spring_max_N, 1),
            "recommended_config": "Dual parallel CF10-25 Yellow Die Springs (2x k~3.7 -> k_eff~7.4 N/mm, 0-70 N smooth adjustment with 300k+ cycle life)",
        },
        "motor_candidates": motors,
        "stability_and_anchoring": stability,
        "cord_contact_safety": contact_checks,
    }


def main() -> None:
    inp = DesignInputs()
    results = run_calculations(inp)
    out_path = Path(__file__).parent / "calc_summary.json"
    out_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=== SMART CURTAIN DRIVE MODULE: PHYSICS SUMMARY ===")
    print(f"Effective friction (120-deg TPU/Silicone V-cradle): "
          f"Dyneema cons={results['effective_friction']['dyneema_conservative_mu_eff']}, "
          f"worst={results['effective_friction']['dyneema_worst_case_mu_eff']}")
    print("\n--- Torque Envelope (25 N design pull) ---")
    for k, v in results["cord_diameter_torque_envelope"].items():
        print(f"  {k:10s}: R_eff={v['effective_radius_mm']} mm | T_25N={v['torque_design_25N_Nm']} Nm "
              f"({v['torque_design_25N_kgfcm']} kgf·cm) | w/ SF1.5={v['torque_with_SF1.5_Nm']} Nm")
    print("\n--- Pinch Force Requirements ---")
    for k, v in results["pinch_and_traction_analysis"].items():
        print(f"  {k:28s}: F_pinch_req={v['required_pinch_force_N']:5.1f} N | Max pull @35N pinch={v['max_pull_at_35N_pinch_N']:5.1f} N")
    print("\n--- Motor Candidates ---")
    for m in results["motor_candidates"]:
        print(f"  {m['model']}")
        print(f"    Speed={m['linear_speed_mm_per_s']} mm/s (2.5m in {m['time_for_2.5m_curtain_s']}s) | "
              f"Cont Pull={m['continuous_pull_capacity_N']} N | Peak={m['peak_stall_pull_N']} N | "
              f"INA219 Stall Cutoff={m['ina219_cutoff_current_A']} A")
    print("\n--- Stability & Anti-Climb Anchor Mass ---")
    for k, v in results["stability_and_anchoring"].items():
        print(f"  {k:10s}: Min Anchor={v['min_anchor_mass_kg']} kg ({v['min_anchor_weight_N']} N) | "
              f"Floor Tip SF={v['floor_tip_safety_factor']} | Hanging Tilt(unrestrained)={v['hanging_tilt_unrestrained_deg']} deg")
    print(f"\nSaved JSON summary to: {out_path}")


if __name__ == "__main__":
    main()
