#!/usr/bin/env python3
"""Step 9 pre-postprocessing audit across defect/static and defect/relaxation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from _vasp_io import ENERGY_RE, parse_incar, parse_poscar, parse_potcar_metadata, parse_vasprun_energy, sha256_file
from check_vasp_run import assess_run
from manage_recovery import list_continuations

CONSISTENCY_KEYS = ("ENCUT", "PREC", "EDIFF", "LHFCALC", "HFSCREEN", "AEXX", "ISPIN", "ISYM", "LREAL", "LORBIT", "LVHAR", "SIGMA")


def final_relax_dir(relax_orig: Path) -> Path:
    conts = list_continuations(relax_orig)
    return conts[-1][1] if conts else relax_orig


def audit_static_tree(calc_root: Path, energy_tol: float = 1e-4) -> dict[str, Any]:
    static_root = calc_root / "defect" / "static"
    relax_root = calc_root / "defect" / "relaxation"
    bulk_static = static_root / "bulk"
    issues: list[str] = []
    entries: list[dict[str, Any]] = []

    if not bulk_static.is_dir():
        return {"ok": False, "issues": [f"Missing defect-free static reference: {bulk_static}"], "entries": []}

    bulk_incar = parse_incar(bulk_static / "INCAR") if (bulk_static / "INCAR").is_file() else {}
    bulk_potcar = [m.get("titel") for m in parse_potcar_metadata(bulk_static / "POTCAR")] if (bulk_static / "POTCAR").is_file() else []

    static_dirs = sorted(p.parent for p in static_root.rglob("INCAR"))
    for sdir in static_dirs:
        rel = sdir.relative_to(static_root)
        entry_issues: list[str] = []

        # Map static path back to relaxation path (inserting hybrid_relaxation if inter_<sp>/site_* or random_*)
        if rel.parts[0].startswith("inter_") and "hybrid_relaxation" not in rel.parts:
            r_orig = relax_root / rel.parts[0] / "hybrid_relaxation" / Path(*rel.parts[1:])
        else:
            r_orig = relax_root / rel

        if not r_orig.is_dir():
            entry_issues.append(f"Missing source relaxation directory: {r_orig}")
            r_final = None
        else:
            r_final = final_relax_dir(r_orig)
            r_status = assess_run(r_final, kind="relaxation")
            if not r_status.get("ok"):
                entry_issues.append(f"Source relaxation {r_final} not converged: {r_status.get('verdict')}")
            if not (r_final / "CONTCAR").is_file() or not (sdir / "POSCAR").is_file():
                entry_issues.append("Missing source CONTCAR or static POSCAR")
            elif sha256_file(r_final / "CONTCAR") != sha256_file(sdir / "POSCAR"):
                # Fallback structural comparison if formatting differs slightly
                try:
                    c_pos = parse_poscar(r_final / "CONTCAR")
                    s_pos = parse_poscar(sdir / "POSCAR")
                    if c_pos["species"] != s_pos["species"] or c_pos["counts"] != s_pos["counts"] or abs(c_pos["volume"] - s_pos["volume"]) > 1e-4:
                        entry_issues.append(f"Static POSCAR does not match converged CONTCAR in {r_final}")
                except Exception as exc:
                    entry_issues.append(f"Failed POSCAR/CONTCAR comparison: {exc}")

        for req in ("INCAR", "POSCAR", "KPOINTS", "POTCAR", "OUTCAR", "vasprun.xml"):
            if not (sdir / req).is_file():
                entry_issues.append(f"Missing required static file: {req}")

        s_status = assess_run(sdir, kind="static")
        if not s_status.get("ok"):
            entry_issues.append(f"Static calculation incomplete: {s_status.get('verdict')}")

        # Energy agreement between vasprun.xml and OUTCAR energy(sigma->0)
        e_out = s_status.get("outcar_energy")
        e_vr = parse_vasprun_energy(sdir / "vasprun.xml") if (sdir / "vasprun.xml").is_file() else None
        if e_out is None or e_vr is None:
            entry_issues.append("Could not extract both OUTCAR energy(sigma->0) and vasprun.xml e_0_energy")
        elif abs(e_out - e_vr) > energy_tol:
            entry_issues.append(f"Energy mismatch OUTCAR ({e_out}) vs vasprun.xml ({e_vr})")

        # Consistency with bulk static reference
        if sdir != bulk_static and (sdir / "INCAR").is_file():
            s_incar = parse_incar(sdir / "INCAR")
            for k in CONSISTENCY_KEYS:
                if s_incar.get(k) != bulk_incar.get(k):
                    entry_issues.append(f"INCAR {k} differs from bulk static ({s_incar.get(k)} vs {bulk_incar.get(k)})")

        issues.extend(f"[{rel}] {msg}" for msg in entry_issues)
        entries.append({
            "rel_path": str(rel),
            "source_relax": str(r_final) if r_final else None,
            "ok": len(entry_issues) == 0,
            "outcar_energy": e_out,
            "vasprun_energy": e_vr,
            "issues": entry_issues,
        })

    return {
        "ok": len(issues) == 0 and len(entries) > 0,
        "calc_root": str(calc_root),
        "bulk_potcars": bulk_potcar,
        "checked_statics": len(entries),
        "issues": issues,
        "entries": entries,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit DefectSkills defect/static hierarchy before postprocessing.")
    ap.add_argument("calc_root", help="Material calculation root directory")
    ap.add_argument("--energy-tol", type=float, default=1e-4, help="Max |OUTCAR - vasprun.xml| energy difference in eV")
    args = ap.parse_args()

    res = audit_static_tree(Path(args.calc_root).resolve(), energy_tol=args.energy_tol)
    print(json.dumps(res, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
