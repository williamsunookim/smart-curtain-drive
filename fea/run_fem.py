"""
3D Finite Element Analysis (FEM) Structural Verification Suite
using Netgen (STEP -> 3D Tetrahedral C3D10 Mesh) + CalculiX (`ccx.exe`).

Evaluates the 4 highest-stressed PLA-CF structural components under WORST-CASE loads
(70 N max spring pinch force & 38 N / 0.66 N·m stall cutoff torque):
  1. `pinch_carriage.step`       : 70 N dual-spring upward pinch reacting on M5 idler axle
  2. `drive_roller_pla_cf.step`  : 70 N radial pinch + 0.66 N·m stall torque on 10 mm hex stem
  3. `gear_driven_48t.step`      : 0.66 N·m stall torque (F_t=27.5 N, F_r=10 N) on active tooth
  4. `main_housing.step`         : 70 N downward spring reaction on captive M6 hex nut bridge

Material Model (Conservative FDM PLA-CF, 5 perimeters / 45-50% infill):
  - Effective E  = 3800 MPa (knocked down from solid 5000 MPa for FDM infill)
  - Poisson nu   = 0.35
  - XY Yield     = 45.0 MPa
  - Z-Layer Safe = 25.0 MPa (conservative weakest-direction FDM allowable)
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from netgen.occ import OCCGeometry
from netgen.meshing import MeshingParameters

REPO_ROOT = Path(__file__).resolve().parent.parent
STEP_PARTS_DIR = REPO_ROOT / "exports" / "step" / "parts"
FEA_DIR = REPO_ROOT / "fea"
FEA_WORK_DIR = FEA_DIR / "work"
CCX_EXE = Path(r"C:\Users\irlab\.cache\cad\base\c2a43e389456ca50\Scripts\ccx.exe")

# Conservative FDM PLA-CF elastic & strength properties (mm, N, MPa unit system)
E_PLA_CF_MPA = 3800.0
NU_PLA_CF = 0.35
YIELD_XY_MPA = 45.0
ALLOW_Z_MPA = 25.0


def mesh_step_to_c3d10(step_path: Path, maxh: float = 3.0) -> tuple[np.ndarray, list[list[int]]]:
    """
    Import a STEP file via Netgen OCCGeometry, generate a 3D tetrahedral mesh,
    upgrade to 2nd-order 10-node tetrahedra (C3D10), and return:
      - coords: (N, 3) float array (1-indexed node ID = row + 1)
      - elems: list of 10-node CalculiX C3D10 connectivity lists (1-indexed)
    """
    geo = OCCGeometry(str(step_path))
    mp = MeshingParameters(maxh=maxh, minh=max(0.5, maxh * 0.2), curvaturesafety=2.0, optsteps3d=5)
    mesh = geo.GenerateMesh(mp=mp)
    mesh.SecondOrder()

    pts = mesh.Points()
    coords = np.array([[p[0], p[1], p[2]] for p in pts], dtype=np.float64)

    elems: list[list[int]] = []
    used_nodes: set[int] = set()
    target_pairs = [(0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3)]
    for el in mesh.Elements3D():
        v = [int(x.nr) for x in el.points]
        if len(v) == 10:
            p0, p1, p2, p3 = coords[v[0] - 1], coords[v[1] - 1], coords[v[2] - 1], coords[v[3] - 1]
            vol6 = float(np.dot(np.cross(p1 - p0, p2 - p0), p3 - p0))
            if abs(vol6) < 1e-5:
                continue  # Skip degenerate flat sliver tet
            corners = [v[0], v[1], v[2], v[3]]
            if vol6 < 0:
                corners[1], corners[2] = corners[2], corners[1]
            mids = list(v[4:])
            # Unique greedy matching of each mid-edge node to its exact edge midpoint
            remaining = list(mids)
            ordered_mids = []
            for a, b in target_pairs:
                expected = 0.5 * (coords[corners[a] - 1] + coords[corners[b] - 1])
                rem_coords = np.array([coords[m - 1] for m in remaining])
                best_k = int(np.argmin(np.linalg.norm(rem_coords - expected, axis=1)))
                mid_idx = remaining.pop(best_k)
                coords[mid_idx - 1] = expected
                ordered_mids.append(mid_idx)
            conn = corners + ordered_mids
            elems.append(conn)
            used_nodes.update(conn)

    assert len(elems) > 0 and len(elems[0]) == 10, "Expected C3D10 quadratic tetrahedra!"
    return coords, elems, used_nodes


def write_ccx_inp(
    inp_path: Path,
    coords: np.ndarray,
    elems: list[list[int]],
    fixed_nodes: list[int],
    nodal_loads: list[tuple[int, float, float, float]],
) -> None:
    """Write a complete CalculiX .inp static elastic analysis file (N, mm, MPa)."""
    elem_type = "C3D10" if len(elems[0]) == 10 else "C3D4"
    lines: list[str] = [
        "*HEADING",
        f"Smart Curtain PLA-CF FEM: {inp_path.stem}",
        "*NODE, NSET=NALL",
    ]
    for idx, (x, y, z) in enumerate(coords, start=1):
        lines.append(f"{idx}, {x:.6f}, {y:.6f}, {z:.6f}")

    lines.append(f"*ELEMENT, TYPE={elem_type}, ELSET=EALL")
    for idx, conn in enumerate(elems, start=1):
        lines.append(f"{idx}, " + ", ".join(str(n) for n in conn))

    lines.append("*NSET, NSET=NFIX")
    for i in range(0, len(fixed_nodes), 12):
        lines.append(", ".join(str(n) for n in fixed_nodes[i : i + 12]))

    lines.extend([
        "*MATERIAL, NAME=PLA_CF",
        "*ELASTIC",
        f"{E_PLA_CF_MPA:.1f}, {NU_PLA_CF:.3f}",
        "*SOLID SECTION, ELSET=EALL, MATERIAL=PLA_CF",
        "*BOUNDARY",
        "NFIX, 1, 3, 0.0",
        "*STEP",
        "*STATIC",
        "*CLOAD",
    ])
    for nid, fx, fy, fz in nodal_loads:
        if abs(fx) > 1e-9:
            lines.append(f"{nid}, 1, {fx:.6f}")
        if abs(fy) > 1e-9:
            lines.append(f"{nid}, 2, {fy:.6f}")
        if abs(fz) > 1e-9:
            lines.append(f"{nid}, 3, {fz:.6f}")

    lines.extend([
        "*NODE PRINT, NSET=NFIX, TOTALS=ONLY",
        "RF",
        "*NODE FILE",
        "U",
        "*EL FILE",
        "S",
        "*END STEP",
    ])
    inp_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_frd(frd_path: Path, n_nodes: int) -> tuple[np.ndarray, np.ndarray]:
    """Parse CalculiX ASCII .frd output -> (disp_xyz (N,3) mm, von_mises (N,) MPa)."""
    disp = np.zeros((n_nodes, 3), dtype=np.float64)
    vm = np.zeros(n_nodes, dtype=np.float64)
    mode = None

    with frd_path.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if line.startswith(" -4  DISP"):
                mode = "DISP"
                continue
            elif line.startswith(" -4  STRESS"):
                mode = "STRESS"
                continue
            elif line.startswith(" -3"):
                mode = None
                continue
            if not line.startswith(" -1"):
                continue

            nid = int(line[3:13])
            if nid < 1 or nid > n_nodes:
                continue
            if mode == "DISP":
                ux = float(line[13:25])
                uy = float(line[25:37])
                uz = float(line[37:49])
                disp[nid - 1] = (ux, uy, uz)
            elif mode == "STRESS":
                sxx = float(line[13:25])
                syy = float(line[25:37])
                szz = float(line[37:49])
                sxy = float(line[49:61])
                syz = float(line[61:73])
                szx = float(line[73:85])
                vm[nid - 1] = math.sqrt(
                    0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2)
                    + 3.0 * (sxy ** 2 + syz ** 2 + szx ** 2)
                )
    return disp, vm


def run_ccx_case(
    name: str,
    step_name: str,
    maxh: float,
    bc_load_fn,
    description: str,
) -> dict:
    """Mesh, solve in CalculiX, parse Von Mises stress & displacement, and return metrics + arrays."""
    FEA_WORK_DIR.mkdir(parents=True, exist_ok=True)
    step_path = STEP_PARTS_DIR / step_name
    print(f"\n[{name}] Meshing {step_name} (maxh={maxh} mm)...")
    coords, elems, used_nodes = mesh_step_to_c3d10(step_path, maxh=maxh)
    print(f"  Mesh: {len(used_nodes)} active C3D10 nodes, {len(elems)} C3D10 elements")

    fixed_nodes, nodal_loads = bc_load_fn(coords)
    # Filter strictly to active element nodes so 100.0% of applied force enters the stiffness matrix!
    fixed_nodes = [n for n in fixed_nodes if n in used_nodes]
    nodal_loads_raw = [(n, fx, fy, fz) for (n, fx, fy, fz) in nodal_loads if n in used_nodes]
    # Re-normalize loads if any non-element node was filtered out
    orig_fx = sum(x[1] for x in nodal_loads)
    orig_fy = sum(x[2] for x in nodal_loads)
    orig_fz = sum(x[3] for x in nodal_loads)
    cnt = len(nodal_loads_raw)
    nodal_loads = [(n, orig_fx / cnt, orig_fy / cnt, orig_fz / cnt) for (n, _, _, _) in nodal_loads_raw]

    print(f"  BCs: {len(fixed_nodes)} fixed nodes, {len(nodal_loads)} loaded nodes | Applied F=({orig_fx:.1f}, {orig_fy:.1f}, {orig_fz:.1f}) N")
    if len(fixed_nodes) < 3 or len(nodal_loads) < 1:
        raise RuntimeError(f"Insufficient BC/load nodes for {name}: fix={len(fixed_nodes)}, load={len(nodal_loads)}")

    inp_path = FEA_WORK_DIR / f"{name}.inp"
    write_ccx_inp(inp_path, coords, elems, fixed_nodes, nodal_loads)

    print(f"  Solving with CalculiX ({CCX_EXE.name})...")
    proc = subprocess.run(
        [str(CCX_EXE), "-i", name],
        cwd=str(FEA_WORK_DIR),
        capture_output=True,
        text=True,
        timeout=240,
    )
    frd_path = FEA_WORK_DIR / f"{name}.frd"
    dat_path = FEA_WORK_DIR / f"{name}.dat"
    if proc.returncode != 0 or not frd_path.exists():
        print(proc.stdout[-800:])
        print(proc.stderr[-800:])
        raise RuntimeError(f"CalculiX failed for {name} (rc={proc.returncode})")

    # Verify exact static force equilibrium from .dat reaction force totals!
    rf_tot = None
    if dat_path.exists():
        dat_lines = dat_path.read_text(encoding="utf-8", errors="ignore").splitlines()
        for i, dl in enumerate(dat_lines):
            if "total force" in dl.lower() and i + 2 < len(dat_lines):
                parts = dat_lines[i + 2].split()
                if len(parts) >= 3:
                    rf_tot = [float(parts[0]), float(parts[1]), float(parts[2])]
    if rf_tot is not None:
        print(f"  [EQUILIBRIUM] Reaction RF=({rf_tot[0]:.2f}, {rf_tot[1]:.2f}, {rf_tot[2]:.2f}) N "
              f"(err={math.hypot(rf_tot[0]+orig_fx, rf_tot[2]+orig_fz):.3f} N)")

    disp, vm = parse_frd(frd_path, len(coords))
    disp_mag = np.linalg.norm(disp, axis=1)
    max_disp_mm = float(np.max(disp_mag))
    max_vm_raw = float(np.max(vm))
    p995_vm = float(np.percentile(vm, 99.5))
    sf_xy = YIELD_XY_MPA / max(p995_vm, 0.01)
    sf_z = ALLOW_Z_MPA / max(p995_vm, 0.01)
    passed = (p995_vm < ALLOW_Z_MPA) and (max_disp_mm < 0.60)

    print(f"  [RESULT] Max disp = {max_disp_mm:.4f} mm | Peak VM (99.5%) = {p995_vm:.2f} MPa (raw max {max_vm_raw:.2f} MPa) "
          f"| SF_XY = {sf_xy:.2f}x | SF_Z = {sf_z:.2f}x | {'PASS' if passed else 'CHECK'}")

    return {
        "name": name,
        "step_file": step_name,
        "description": description,
        "nodes": int(len(used_nodes)),
        "elements_c3d10": int(len(elems)),
        "applied_force_N": [round(orig_fx, 1), round(orig_fy, 1), round(orig_fz, 1)],
        "reaction_force_N": [round(v, 2) for v in rf_tot] if rf_tot else None,
        "max_displacement_mm": round(max_disp_mm, 4),
        "von_mises_p995_MPa": round(p995_vm, 2),
        "von_mises_raw_max_MPa": round(max_vm_raw, 2),
        "safety_factor_pla_cf_xy_45MPa": round(sf_xy, 2),
        "safety_factor_fdm_z_25MPa": round(sf_z, 2),
        "passed": passed,
        "_coords": coords,
        "_vm": vm,
    }


# ===================== BOUNDARY CONDITIONS & LOAD CASES =====================
def bc_pinch_carriage(coords: np.ndarray):
    """70 N worst-case dual-spring upward force reacting against central M5 idler axle."""
    x, y, z = coords[:, 0], coords[:, 1], coords[:, 2]
    # Idler axis at (0, Y, -26.7); fix rear axle bore nodes (r_xz <= 3.5 mm, y >= 6.0)
    r_axle = np.hypot(x, z - (-26.7))
    fixed = np.where((r_axle <= 3.8) & (y >= 5.8))[0] + 1

    # Load: +35 N upward (+Z) on each spring pocket roof (X ~ +/- 19.5, Z in [-29, -24])
    left_spr = np.where((np.hypot(x + 19.5, y - 0.1) <= 5.8) & (z >= -29.5) & (z <= -23.0))[0] + 1
    right_spr = np.where((np.hypot(x - 19.5, y - 0.1) <= 5.8) & (z >= -29.5) & (z <= -23.0))[0] + 1
    loads = []
    for grp in (left_spr, right_spr):
        fz = 35.0 / len(grp)
        for n in grp:
            loads.append((int(n), 0.0, 0.0, fz))
    return fixed.tolist(), loads


def bc_drive_roller(coords: np.ndarray):
    """Combined 70 N radial pinch (+Z) + 0.66 N·m stall torque (52.8 N tangential) on Drive Roller."""
    x, y, z = coords[:, 0], coords[:, 1], coords[:, 2]
    # Double-supported: rear 10 mm hex stem inside 48T gear (Y >= 16.5) + M5 steel through-bolt bore (r <= 2.9, Y <= -5.0)
    r_bore = np.hypot(x, z)
    fixed = np.where((y >= 16.5) | ((y <= -5.0) & (r_bore <= 3.1)))[0] + 1

    # Load on bottom pinch/cord contact arc (Z <= -10.5, Y in [-5.0, +5.0])
    contact = np.where((z <= -10.5) & (y >= -5.0) & (y <= 5.0))[0] + 1
    fz = 70.0 / len(contact)
    fx = 52.8 / len(contact)
    loads = [(int(n), fx, 0.0, fz) for n in contact]
    return fixed.tolist(), loads


def bc_pinion_12t(coords: np.ndarray):
    """0.165 N·m stall torque on 12T Motor Pinion active tooth (F_t = 27.5 N, F_r = 10.0 N, 4 mm D-shaft bore fixed)."""
    x, y, z = coords[:, 0], coords[:, 1], coords[:, 2]
    mx, mz = 28.0, 11.5
    # Fix Ø4 mm D-shaft inner bore (r <= 2.3 mm around motor axis)
    r_shaft = np.hypot(x - mx, z - mz)
    fixed = np.where(r_shaft <= 2.35)[0] + 1

    # Active mesh point facing back toward (0,0) along -(ux, uz) at R = 6.0 mm
    ux, uz = 28.0 / 30.27, 11.5 / 30.27
    tx, tz = -uz, ux
    px, pz = mx - 6.0 * ux, mz - 6.0 * uz
    tooth_nodes = np.where(np.hypot(x - px, z - pz) <= 1.6)[0] + 1
    ft = 27.5 / len(tooth_nodes)
    fr = 10.0 / len(tooth_nodes)
    fx = -ft * tx + fr * ux
    fz = -ft * tz + fr * uz
    loads = [(int(n), fx, 0.0, fz) for n in tooth_nodes]
    return fixed.tolist(), loads


def bc_driven_gear_48t(coords: np.ndarray):
    """0.66 N·m stall cutoff torque on SINGLE active meshing tooth of 48T gear (F_t = 27.5 N, F_r = 10.0 N)."""
    x, y, z = coords[:, 0], coords[:, 1], coords[:, 2]
    r_xz = np.hypot(x, z)
    fixed = np.where(r_xz <= 6.8)[0] + 1

    ux, uz = 28.0 / 30.27, 11.5 / 30.27
    tx, tz = -uz, ux
    mx, mz = 24.0 * ux, 24.0 * uz
    # Single-tooth contact patch (radius 1.6 mm -> concentrates full 27.5 N on ONE tooth!)
    tooth_nodes = np.where(np.hypot(x - mx, z - mz) <= 1.6)[0] + 1
    ft = 27.5 / len(tooth_nodes)
    fr = 10.0 / len(tooth_nodes)
    fx = ft * tx - fr * ux
    fz = ft * tz - fr * uz
    loads = [(int(n), fx, 0.0, fz) for n in tooth_nodes]
    return fixed.tolist(), loads


def bc_main_housing_bridge(coords: np.ndarray):
    """70 N downward spring reaction on captive M6 hex nut bridge in Main Housing."""
    x, y, z = coords[:, 0], coords[:, 1], coords[:, 2]
    # Fix bottom mounting pads where housing bolts to weighted base (Z <= -57.2, |X| >= 24)
    fixed = np.where((z <= -57.2) & (np.abs(x) >= 24.0))[0] + 1

    # Apply -70 N downward (-Z) on captive M6 hex nut seat at (X=0, Y=0.1, Z in [-56.5, -51.0])
    nut_seat = np.where((np.hypot(x, y - 0.1) <= 7.0) & (z >= -56.5) & (z <= -50.5))[0] + 1
    fz = -70.0 / len(nut_seat)
    loads = [(int(n), 0.0, 0.0, fz) for n in nut_seat]
    return fixed.tolist(), loads


def plot_summary(results: list[dict], out_png: Path) -> None:
    """Create a crisp 2x2 Von Mises stress contour scatter summary plot."""
    fig, axes = plt.subplots(2, 2, figsize=(13, 10), dpi=160)
    fig.patch.set_facecolor("#f8fafc")
    fig.suptitle(
        "Smart Curtain Drive Module v2.2 — CalculiX 3D FEM Structural Verification (PLA-CF, Worst-Case 70 N / 0.66 N·m)",
        fontsize=13,
        fontweight="bold",
        color="#0f172a",
        y=0.98,
    )

    views = [
        ("pinch_carriage", (0, 2), ("X (mm)", "Z (mm)")),
        ("drive_roller_pla_cf", (1, 2), ("Y (mm)", "Z (mm)")),
        ("gear_pinion_12t", (0, 2), ("X (mm)", "Z (mm)")),
        ("main_housing", (0, 2), ("X (mm)", "Z (mm)")),
    ]
    # Plot top 4 most critical cases (pinch_carriage, drive_roller, gear_pinion_12t, main_housing)
    by_name = {r["name"]: r for r in results}
    plot_list = [by_name[v[0]] for v in views]

    for ax, res, (_, (i0, i1), (xl, yl)) in zip(axes.flat, plot_list, views):
        c = res["_coords"]
        vm = res["_vm"]
        vmax = max(1.0, res["von_mises_p995_MPa"] * 1.15)
        order = np.argsort(vm)
        sc = ax.scatter(
            c[order, i0],
            c[order, i1],
            c=np.clip(vm[order], 0, vmax),
            cmap="turbo",
            s=4,
            alpha=0.85,
            edgecolors="none",
        )
        cb = fig.colorbar(sc, ax=ax, fraction=0.046, pad=0.04)
        cb.set_label("Von Mises Stress (MPa)", fontsize=8.5)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel(xl, fontsize=9)
        ax.set_ylabel(yl, fontsize=9)
        ax.set_facecolor("#ffffff")
        status = "PASS" if res["passed"] else "CHECK"
        ax.set_title(
            f"{res['name']} [{status}]\n"
            f"Peak(99.5%): {res['von_mises_p995_MPa']:.2f} MPa | "
            f"Max Disp: {res['max_displacement_mm']:.3f} mm | "
            f"SF(Z-25MPa): {res['safety_factor_fdm_z_25MPa']:.1f}x",
            fontsize=9.5,
            fontweight="bold",
            color="#0f172a",
        )
        ax.grid(True, linestyle=":", alpha=0.35)

    plt.tight_layout(rect=[0, 0.02, 1, 0.94])
    fig.text(
        0.5,
        0.008,
        "Material: Conservative FDM PLA-CF (E=3800 MPa, XY Yield=45 MPa, Weakest Z-Layer Allowable=25 MPa) · Solver: Netgen C3D10 + CalculiX ccx",
        ha="center",
        fontsize=8.5,
        color="#475569",
    )
    fig.savefig(str(out_png), dpi=160)
    plt.close(fig)
    print(f"\nSaved FEM stress summary plot to: {out_png}")


def main() -> None:
    cases = [
        ("pinch_carriage", "pinch_carriage.step", 2.8, bc_pinch_carriage,
         "70 N worst-case dual CF10-25 spring pinch force reacting on M5 idler axle"),
        ("drive_roller_pla_cf", "drive_roller_pla_cf.step", 2.6, bc_drive_roller,
         "70 N radial pinch + 0.66 N·m stall torque (double-supported M5 shaft + rear hex)"),
        ("gear_pinion_12t", "gear_pinion_12t.step", 1.4, bc_pinion_12t,
         "0.165 N·m stall torque (27.5 N tangential + 10 N radial) on single 12T motor pinion tooth"),
        ("gear_driven_48t", "gear_driven_48t.step", 2.8, bc_driven_gear_48t,
         "0.66 N·m stall cutoff torque (27.5 N tangential + 10 N radial) on single 48T gear tooth"),
        ("main_housing", "main_housing.step", 4.8, bc_main_housing_bridge,
         "70 N downward spring reaction force on captive M6 hex nut bridge"),
    ]

    results = []
    for name, step_name, maxh, fn, desc in cases:
        res = run_ccx_case(name, step_name, maxh, fn, desc)
        results.append(res)

    plot_summary(results, FEA_DIR / "fem_stress_summary.png")

    # Save clean JSON without raw numpy arrays
    json_out = {
        "material_model": {
            "name": "Conservative FDM PLA-CF (5 perimeters, 45-50% infill)",
            "E_MPa": E_PLA_CF_MPA,
            "nu": NU_PLA_CF,
            "yield_xy_MPa": YIELD_XY_MPA,
            "allowable_z_layer_MPa": ALLOW_Z_MPA,
        },
        "all_passed": all(r["passed"] for r in results),
        "cases": [{k: v for k, v in r.items() if not k.startswith("_")} for r in results],
    }
    out_json = FEA_DIR / "fem_results.json"
    out_json.write_text(json.dumps(json_out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved FEM JSON results to: {out_json}")
    print("ALL CASES PASSED:" if json_out["all_passed"] else "WARNING: SOME CASE NEEDS REVIEW!")


if __name__ == "__main__":
    main()
