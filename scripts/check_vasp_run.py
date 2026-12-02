#!/usr/bin/env python3
"""Check VASP OUTCAR/vasprun.xml/CONTCAR convergence and classify failure recovery."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

from _vasp_io import EDIFF_RE, ENERGY_RE, NELM_RE, parse_incar, parse_poscar, parse_vasprun_energy

SOLVER_ERROR_PATTERNS = (
    "ERROR in subspace rotation",
    "ZHEGV",
    "EDDDAV: Call to ZHEGV failed",
    "FEXCP",
    "SGRCON",
    "Sub-Space-Matrix is not hermitian",
)
NON_FINITE_RE = re.compile(r"\b(?:NaN|nan|INF|inf|-inf|Infinity)\b|\*{6,}")
DAV_STEP_RE = re.compile(r"^\s*(?:DAV|RMM|CG|SDA):\s+(\d+)\s+([-+]?\d+\.\d+E[+-]\d+)\s+([-+]?\d+\.\d+E[+-]\d+)", re.MULTILINE)


def parse_max_force(outcar_text: str) -> float | None:
    marker = "TOTAL-FORCE (eV/Angst)"
    idx = outcar_text.rfind(marker)
    if idx == -1:
        return None
    lines = outcar_text[idx:].splitlines()[2:]
    max_f = 0.0
    found = False
    for line in lines:
        s = line.strip()
        if s.startswith("---"):
            break
        parts = s.split()
        if len(parts) < 6:
            break
        fx, fy, fz = float(parts[3]), float(parts[4]), float(parts[5])
        if not (math.isfinite(fx) and math.isfinite(fy) and math.isfinite(fz)):
            return float("nan")
        max_f = max(max_f, math.sqrt(fx * fx + fy * fy + fz * fz))
        found = True
    return max_f if found else None


def check_electronic_convergence(outcar_text: str) -> tuple[bool, int | None, int]:
    nelm_m = NELM_RE.search(outcar_text)
    ediff_m = EDIFF_RE.search(outcar_text)
    nelm = int(nelm_m.group(1)) if nelm_m else 60
    ediff = float(ediff_m.group(1).replace("D", "E").replace("d", "e")) if ediff_m else 1e-4

    # Split by ionic iteration markers if present
    blocks = outcar_text.split("Iteration")
    last_block = blocks[-1] if blocks else outcar_text
    steps = DAV_STEP_RE.findall(last_block)
    if not steps:
        return False, None, 0
    last_step_num = int(steps[-1][0])
    last_de = abs(float(steps[-1][2]))
    converged = last_step_num < nelm and last_de <= ediff * 1.05
    return converged, last_step_num, nelm


def assess_run(calc_dir: Path, kind: str = "auto", max_force_tol: float = 0.01) -> dict[str, Any]:
    outcar_path = calc_dir / "OUTCAR"
    incar_path = calc_dir / "INCAR"
    vasprun_path = calc_dir / "vasprun.xml"
    contcar_path = calc_dir / "CONTCAR"

    if not outcar_path.is_file():
        return {"ok": False, "verdict": "missing_outcar", "calc_dir": str(calc_dir)}

    text = outcar_path.read_text(encoding="utf-8", errors="replace")
    incar = parse_incar(incar_path) if incar_path.is_file() else {}
    if kind == "auto":
        nsw = int(float(incar.get("NSW", "0"))) if "NSW" in incar else 0
        ibrion = int(float(incar.get("IBRION", "-1"))) if "IBRION" in incar else -1
        kind = "relaxation" if (nsw > 1 and ibrion >= 0) else "static"

    normal_exit = "General timing and accounting informations for this job:" in text
    has_non_finite = bool(NON_FINITE_RE.search(text))
    solver_errors = [p for p in SOLVER_ERROR_PATTERNS if p in text]
    elec_conv, last_elec_step, nelm = check_electronic_convergence(text)

    energies = ENERGY_RE.findall(text)
    final_energy = float(energies[-1].replace("D", "E").replace("d", "e")) if energies else None
    vasprun_energy = parse_vasprun_energy(vasprun_path) if vasprun_path.is_file() else None

    if has_non_finite or solver_errors:
        return {
            "ok": False,
            "kind": kind,
            "verdict": "needs_restart_from_scratch" if kind == "relaxation" else "needs_algo_all",
            "reason": "non_finite" if has_non_finite else f"solver_error:{solver_errors}",
            "normal_exit": normal_exit,
            "algo": incar.get("ALGO", "Normal"),
        }

    if kind == "static":
        ok = normal_exit and elec_conv and final_energy is not None
        verdict = "complete" if ok else ("needs_algo_all" if incar.get("ALGO", "Normal").lower() == "normal" else "failed_await_user")
        return {
            "ok": ok,
            "kind": kind,
            "verdict": verdict,
            "normal_exit": normal_exit,
            "electronic_converged": elec_conv,
            "last_elec_step": last_elec_step,
            "nelm": nelm,
            "outcar_energy": final_energy,
            "vasprun_energy": vasprun_energy,
        }

    # Relaxation checks
    ionic_conv = "reached required accuracy - stopping structural energy minimisation" in text
    max_force = parse_max_force(text)
    if max_force is not None and math.isnan(max_force):
        return {"ok": False, "kind": kind, "verdict": "needs_restart_from_scratch", "reason": "non_finite_force"}

    contcar_valid = False
    contcar_error = None
    if contcar_path.is_file() and contcar_path.stat().st_size > 0:
        try:
            pos = parse_poscar(contcar_path)
            contcar_valid = pos["volume"] > 0
        except Exception as exc:
            contcar_error = str(exc)
    else:
        contcar_error = "CONTCAR missing or empty"

    if not contcar_valid:
        return {"ok": False, "kind": kind, "verdict": "needs_restart_from_scratch", "reason": f"unreadable_contcar:{contcar_error}"}

    force_ok = max_force is not None and max_force <= max_force_tol + 1e-9
    ok = normal_exit and elec_conv and ionic_conv and force_ok
    verdict = "complete" if ok else "needs_continuation"
    return {
        "ok": ok,
        "kind": kind,
        "verdict": verdict,
        "normal_exit": normal_exit,
        "electronic_converged": elec_conv,
        "ionic_converged": ionic_conv,
        "max_force": max_force,
        "max_force_tol": max_force_tol,
        "contcar_valid": contcar_valid,
        "outcar_energy": final_energy,
        "vasprun_energy": vasprun_energy,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Check VASP run completion and failure classification.")
    ap.add_argument("calc_dir", help="VASP calculation directory")
    ap.add_argument("--kind", choices=["auto", "relaxation", "static"], default="auto")
    ap.add_argument("--max-force", type=float, default=0.01)
    args = ap.parse_args()

    res = assess_run(Path(args.calc_dir).resolve(), kind=args.kind, max_force_tol=args.max_force)
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
