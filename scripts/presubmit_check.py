#!/usr/bin/env python3
"""Pre-submission validator for DefectSkills VASP calculation directories."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from _host_kpoints import check_host_mesh
from _vasp_io import (
    parse_incar,
    parse_kpoints,
    parse_magmom_list,
    parse_poscar,
    parse_potcar_metadata,
    parse_vasp_bool,
    potcar_element,
)

STAGE_RULES: dict[str, dict[str, Any]] = {
    "unitcell_relax": {
        "required": {"ISTART": 0, "ICHARG": 2, "PREC": "Accurate", "LASPH": True, "ISIF": 3, "IBRION": 2, "NSW": 200, "EDIFFG": -0.01, "EDIFF": 1e-6, "ISMEAR": 0, "SIGMA": 0.01, "LWAVE": False, "LCHARG": False, "LHFCALC": True, "HFSCREEN": 0.2},
        "forbidden": {"LREAL", "ISPIN"},
    },
    "dos": {
        "required": {"ISTART": 0, "ICHARG": 2, "PREC": "Accurate", "LASPH": True, "EDIFF": 1e-6, "ISMEAR": 0, "NEDOS": 10001, "LORBIT": 11, "LHFCALC": True, "HFSCREEN": 0.2},
        "forbidden": {"IBRION", "NSW", "EDIFFG", "ISIF", "LREAL"},
    },
    "band": {
        "required": {"ISTART": 0, "ICHARG": 2, "PREC": "Accurate", "LASPH": True, "EDIFF": 1e-6, "ISMEAR": 0, "SIGMA": 0.01, "LORBIT": 11, "LHFCALC": True, "HFSCREEN": 0.2},
        "forbidden": {"IBRION", "NSW", "EDIFFG", "ISIF", "NEDOS", "LREAL"},
    },
    "dielectric_pbe": {
        "required": {"ISTART": 0, "ICHARG": 2, "PREC": "Accurate", "LASPH": True, "EDIFF": 1e-8, "ISMEAR": 0, "SIGMA": 0.01, "LEPSILON": True, "IBRION": 8, "NSW": 1},
        "forbidden": {"LHFCALC", "HFSCREEN", "AEXX", "PRECFOCK", "LOPTICS", "EDIFFG", "ISIF", "LREAL", "NEDOS"},
    },
    "dielectric_ionic": {
        "required": {"ISTART": 0, "ICHARG": 2, "PREC": "Accurate", "LASPH": True, "EDIFF": 1e-8, "ISMEAR": 0, "SIGMA": 0.01, "LEPSILON": True, "IBRION": 8, "NSW": 1},
        "forbidden": {"LHFCALC", "HFSCREEN", "AEXX", "PRECFOCK", "LOPTICS", "EDIFFG", "ISIF", "LREAL", "NEDOS"},
    },
    "dielectric_electronic": {
        "required": {"ISTART": 0, "ICHARG": 2, "PREC": "Accurate", "LASPH": True, "EDIFF": 1e-8, "ISMEAR": 0, "SIGMA": 0.01, "LOPTICS": True, "LHFCALC": True, "HFSCREEN": 0.2},
        "forbidden": {"LEPSILON", "IBRION", "NSW", "EDIFFG", "ISIF", "LREAL"},
    },
    "phase_diagram_relax": {
        "required": {"ISTART": 0, "ICHARG": 2, "PREC": "Accurate", "LASPH": True, "IBRION": 2, "NSW": 200, "EDIFFG": -0.01, "EDIFF": 1e-6, "ISMEAR": 0, "SIGMA": 0.01, "LWAVE": False, "LCHARG": False, "LHFCALC": True, "HFSCREEN": 0.2},
        "forbidden": {"LREAL"},
    },
    "defect_pbe_screen": {
        "required": {"ISTART": 0, "ICHARG": 2, "PREC": "Accurate", "LASPH": True, "ISPIN": 2, "ISYM": 0, "ISIF": 2, "IBRION": 2, "NSW": 200, "EDIFFG": -0.01, "EDIFF": 1e-5, "ISMEAR": 0, "SIGMA": 0.05, "LREAL": "Auto", "LWAVE": False, "LCHARG": False},
        "forbidden": {"LHFCALC", "HFSCREEN", "AEXX", "PRECFOCK"},
    },
    "defect_relax": {
        "required": {"ISTART": 0, "ICHARG": 2, "PREC": "Accurate", "LASPH": True, "ISPIN": 2, "ISYM": 0, "ISIF": 2, "IBRION": 2, "NSW": 200, "EDIFFG": -0.01, "EDIFF": 1e-5, "ISMEAR": 0, "SIGMA": 0.05, "LREAL": "Auto", "PRECFOCK": "Fast", "LWAVE": False, "LCHARG": False, "LHFCALC": True, "HFSCREEN": 0.2},
        "forbidden": set(),
    },
    "defect_static": {
        "required": {"ISTART": 0, "ICHARG": 2, "PREC": "Accurate", "LASPH": True, "ISPIN": 2, "ISYM": 0, "EDIFF": 1e-6, "ISMEAR": 0, "SIGMA": 0.01, "LREAL": False, "LWAVE": True, "LCHARG": True, "LORBIT": 11, "LVHAR": True, "LHFCALC": True, "HFSCREEN": 0.2},
        "forbidden": {"IBRION", "NSW", "EDIFFG", "ISIF"},
    },
}


def check_value_match(actual_raw: str, expected: Any) -> bool:
    if isinstance(expected, bool):
        return parse_vasp_bool(actual_raw) is expected
    if isinstance(expected, int):
        try:
            return float(actual_raw) == expected
        except ValueError:
            return False
    if isinstance(expected, float):
        try:
            return math.isclose(float(actual_raw.replace("D", "E").replace("d", "e")), expected, rel_tol=1e-9, abs_tol=1e-12)
        except ValueError:
            return False
    return actual_raw.strip().lower() == str(expected).strip().lower()


# Match paths relative to the confirmed material root. Indices start at one;
# the charge is a signed integer written without padding or a leading plus.
_ELEMENT = r"[A-Z][a-z]?"
_INDEX = r"[1-9][0-9]*"
_CHARGE = rf"charge_(?:0|-?{_INDEX})"
_TRIAL = rf"(?:site|random)_{_INDEX}"
_POINT_DEFECT = rf"(?:vac_{_INDEX}_{_ELEMENT}|as_{_INDEX}_{_ELEMENT}_on_{_ELEMENT}|{_ELEMENT}_{_INDEX}_{_ELEMENT})"
_INTERSTITIAL = rf"inter_{_ELEMENT}"
_HYBRID_DEFECT = rf"(?:bulk|{_POINT_DEFECT}/{_CHARGE}|{_INTERSTITIAL}/hybrid_relaxation/{_TRIAL}/{_CHARGE})"
_CONTINUATION = rf"(?:/continue_{_INDEX})?"
# Only Materials Project entries have a prescribed identifier/formula format.
_PHASE_ENTRY = r"(?:mp-[0-9]+_[^/_\s]+|(?!mp-)[^/]+)"
_STAGE_PATHS = {
    "unitcell_relax": rf"unitcell/relax_[12]{_CONTINUATION}",
    "dos": "dos",
    "band": "band",
    "dielectric_pbe": "dielectric",
    "dielectric_ionic": "dielectric/ionic",
    "dielectric_electronic": "dielectric/electronic",
    "phase_diagram_relax": rf"phase_diagram/{_PHASE_ENTRY}/relax_[12]{_CONTINUATION}",
    "defect_pbe_screen": rf"defect/relaxation/{_INTERSTITIAL}/PBE_screening/{_TRIAL}/{_CHARGE}{_CONTINUATION}",
    "defect_relax": rf"defect/relaxation/{_HYBRID_DEFECT}{_CONTINUATION}",
    "defect_static": rf"defect/static/{_HYBRID_DEFECT}",
}


def check_path_hierarchy(calc_dir: Path, calc_root: Path | None, stage: str) -> list[str]:
    calc_dir = calc_dir.resolve()
    if calc_root is None:
        # Infer only a formula-named root with a recognized direct child. A
        # matching suffix alone could be a copy under scripts/ or backup/.
        top_dirs = {
            "unitcell", "dos", "band", "dielectric", "phase_diagram", "defect",
            "analysis", "scripts", "backup",
        }
        roots = [
            path.parent for path in (calc_dir, *calc_dir.parents)
            if path.name in top_dirs and re.fullmatch(r"(?:[A-Z][a-z]?[0-9.]*)+", path.parent.name)
        ]
        if len(roots) != 1:
            return [f"Cannot determine the material root for {calc_dir}; provide --calc-root"]
        calc_root = roots[0]

    try:
        rel = calc_dir.relative_to(calc_root.resolve())
    except ValueError:
        return [f"Working directory {calc_dir} is not inside calc_root {calc_root}"]
    if re.fullmatch(_STAGE_PATHS[stage], rel.as_posix()) is None:
        return [f"Unexpected working directory for {stage}: {rel} (relative to {calc_root})"]
    return []


def infer_charge_from_path(calc_dir: Path) -> int | None:
    leaf = calc_dir.parent.name if re.fullmatch(r"continue_[1-9]\d*", calc_dir.name) else calc_dir.name
    if leaf == "bulk":
        return 0
    match = re.fullmatch(r"charge_(-?\d+)", leaf)
    return int(match.group(1)) if match else None


def is_molecular_reference_cell(lattice: list[list[float]]) -> bool:
    # Dot products check 20 Å sides and right angles, even for a rotated cube.
    for i, vector in enumerate(lattice):
        for j in range(i + 1):
            dot = sum(a * b for a, b in zip(vector, lattice[j]))
            expected = 20.0 ** 2 if i == j else 0.0
            if not math.isclose(dot, expected, abs_tol=1e-3):  # Å², for rounded POSCAR vectors
                return False
    return True


def gamma_only(kpoints: dict[str, Any]) -> bool:
    if kpoints["kind"] == "automatic":
        return (kpoints["mode"].startswith(("g", "m")) and kpoints["mesh"] == [1, 1, 1]
                and len(kpoints["shift"]) == 3 and all(abs(s) < 1e-9 for s in kpoints["shift"]))
    if kpoints["count"] != 1 or not kpoints["mode"].startswith(("r", "c", "k")):
        return False
    point, weight = kpoints["points"][0]
    return all(abs(coord) < 1e-9 for coord in point) and weight > 0


def check_oxygen_triplet(incar: dict[str, str], errors: list[str], warnings: list[str]) -> None:
    if not check_value_match(incar.get("ISPIN", ""), 2):
        errors.append("An O2 molecular triplet requires ISPIN = 2")
        return
    nupdown = incar.get("NUPDOWN", "-1")
    constrained = check_value_match(nupdown, 2)
    if not constrained and not check_value_match(nupdown, -1):
        errors.append("For an O2 triplet, use NUPDOWN = 2 or leave the spin unconstrained")
        return
    # With ICHARG=2, the default is one initial Bohr magneton per O atom.
    try:
        moments = parse_magmom_list(incar.get("MAGMOM", "2*1"))
    except ValueError:
        moments = []
    if len(moments) != 2 or not all(math.isfinite(m) for m in moments):
        errors.append("O2 MAGMOM must contain two finite initial moments")
    elif not constrained and math.isclose(sum(moments), 0.0, abs_tol=1e-8):
        errors.append("Unconstrained O2 MAGMOM must seed a net moment for the triplet")
    elif not constrained:
        warnings.append("O2 has unconstrained spin. Verify a final moment of 2 Bohr magnetons in magnitude")
    elif not math.isclose(sum(moments), 2.0, abs_tol=1e-6):
        warnings.append("The initial O2 MAGMOM sum differs from the constrained NUPDOWN = 2")


def effective_dos_nbands(dos: Path, supplied: int | None) -> int:
    """Read VASP's effective count after parallelization, rather than the INCAR request."""
    reported = {}
    outcar = dos / "OUTCAR"
    if outcar.is_file():
        with outcar.open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                match = re.search(r"number of bands\s+NBANDS\s*=\s*(\d+)\b", line, re.IGNORECASE)
                if match:
                    reported["OUTCAR"] = int(match.group(1))
                    break
    xml = dos / "vasprun.xml"
    if xml.is_file():
        # The effective parameters precede the eigenvalues and other large arrays.
        with xml.open("rb") as stream:
            for _, elem in ET.iterparse(stream):
                if elem.tag == "parameters":
                    value = elem.findtext(".//i[@name='NBANDS']")
                    if value is not None:
                        reported["vasprun.xml"] = int(value)
                    break
    if reported:
        counts = set(reported.values())
        if len(counts) != 1 or min(counts) < 1:
            raise ValueError(f"Inconsistent or invalid effective DOS NBANDS: {reported}")
        count = counts.pop()
        if supplied is not None and supplied != count:
            raise ValueError(f"--dos-nbands {supplied} disagrees with effective DOS NBANDS = {count}")
        return count
    if outcar.exists() or xml.exists():
        raise ValueError("DOS output exists but does not report an effective NBANDS")
    if supplied is None or supplied < 1:
        raise ValueError("Missing effective DOS NBANDS. For an input-only check, supply a positive --dos-nbands")
    return supplied


def check_submit_script(script_path: Path) -> list[str]:
    errors: list[str] = []
    if not script_path.is_file():
        return [f"Submission script missing: {script_path}"]
    text = script_path.read_text(encoding="utf-8", errors="replace")
    is_slurm = "#SBATCH" in text
    is_pbs = "#PBS" in text
    if not (is_slurm or is_pbs):
        errors.append(f"No #SBATCH or #PBS directives found in {script_path}")
        return errors
    if is_slurm:
        for flag, desc in [("-A ", "allocation account"), ("-q ", "queue/qos (-q or -p)"), ("-t ", "wall-time (-t or --time)")]:
            if flag == "-q " and ("-q " not in text and "--qos" not in text and "-p " not in text and "--partition" not in text):
                errors.append(f"Missing Slurm {desc}")
            elif flag == "-t " and ("-t " not in text and "--time" not in text):
                errors.append(f"Missing Slurm {desc}")
            elif flag == "-A " and ("-A " not in text and "--account" not in text):
                errors.append(f"Missing Slurm {desc}")
    return errors


def validate_dir(args: argparse.Namespace) -> dict[str, Any]:
    calc_dir = Path(args.calc_dir).resolve()
    calc_root = Path(args.calc_root).resolve() if args.calc_root else None
    errors: list[str] = []
    warnings: list[str] = []

    errors.extend(check_path_hierarchy(calc_dir, calc_root, args.stage))
    if errors:
        return {"ok": False, "calc_dir": str(calc_dir), "stage": args.stage, "errors": errors, "warnings": warnings}

    required_files = ["INCAR", "POSCAR", "KPOINTS", "POTCAR"]
    missing = [f for f in required_files if not (calc_dir / f).is_file()]
    if missing:
        return {"ok": False, "calc_dir": str(calc_dir), "errors": errors + [f"Missing required files: {missing}"], "warnings": warnings}

    try:
        incar = parse_incar(calc_dir / "INCAR")
        poscar = parse_poscar(calc_dir / "POSCAR")
        potcar_meta = parse_potcar_metadata(calc_dir / "POTCAR")
        kpoints = parse_kpoints(calc_dir / "KPOINTS")
    except (OSError, ValueError, IndexError) as exc:
        errors.append(f"Cannot read calculation inputs: {exc}")
        return {"ok": False, "calc_dir": str(calc_dir), "errors": errors, "warnings": warnings}

    # Species count / POTCAR alignment
    if len(potcar_meta) != len(poscar["species"]):
        errors.append(f"POTCAR dataset count ({len(potcar_meta)}) != POSCAR species count ({len(poscar['species'])})")
    else:
        for sp, pmeta in zip(poscar["species"], potcar_meta):
            titel = pmeta.get("titel") or ""
            if potcar_element(titel) != sp:
                errors.append(f"Species order mismatch: POSCAR {sp!r} vs POTCAR TITEL {titel!r}")

    # Stage rules
    rule = STAGE_RULES[args.stage]
    required_tags = dict(rule["required"])
    if args.stage == "phase_diagram_relax":
        required_tags["ISIF"] = 2 if args.molecular_reference else 3
        if args.molecular_reference:
            if len(poscar["species"]) != 1 or poscar["total_atoms"] < 2:
                errors.append("A molecular elemental reference must contain multiple atoms of one element")
            if not is_molecular_reference_cell(poscar["lattice"]):
                errors.append("A molecular elemental reference requires a 20 Å cubic cell")
            if not gamma_only(kpoints):
                errors.append("A molecular elemental reference requires Gamma-only sampling")
            if poscar["species"] == ["O"] and poscar["counts"] == [2]:
                check_oxygen_triplet(incar, errors, warnings)
    elif args.molecular_reference:
        errors.append("--molecular-reference applies only to phase_diagram_relax")
    if args.stage == "dielectric_electronic":
        required_tags["NEDOS"] = args.optical_nedos
        if args.optical_nedos < 2:
            errors.append("Optical NEDOS must specify at least two frequency points")
        try:
            dos = calc_dir.parent.parent / "dos"
            required_tags["NBANDS"] = 2 * effective_dos_nbands(dos, args.dos_nbands)
        except (ValueError, OSError, ET.ParseError) as exc:
            errors.append(f"Cannot verify optical NBANDS: {exc}")
    for key, exp in required_tags.items():
        if key not in incar:
            errors.append(f"Missing required INCAR tag {key} (expected {exp})")
        elif not check_value_match(incar[key], exp):
            errors.append(f"INCAR {key}={incar[key]!r} does not match expected {exp!r}")
    for key in rule["forbidden"]:
        if key in incar:
            errors.append(f"INCAR tag {key} must be unset/removed for stage {args.stage}")

    if args.encut is not None:
        if "ENCUT" not in incar or not check_value_match(incar["ENCUT"], args.encut):
            errors.append(f"ENCUT mismatch: expected {args.encut}, got {incar.get('ENCUT')}")
    elif "ENCUT" not in incar:
        errors.append("Missing required INCAR tag ENCUT")

    if args.aexx is not None and "LHFCALC" in rule["required"]:
        if "AEXX" not in incar or not check_value_match(incar["AEXX"], args.aexx):
            errors.append(f"AEXX mismatch: expected {args.aexx}, got {incar.get('AEXX')}")

    if args.lmaxmix is not None:
        if "LMAXMIX" not in incar or not check_value_match(incar["LMAXMIX"], args.lmaxmix):
            errors.append(f"LMAXMIX mismatch: expected {args.lmaxmix}, got {incar.get('LMAXMIX')}")

    # Defect-specific checks: MAGMOM and NELECT
    if args.stage.startswith("defect_"):
        if "MAGMOM" not in incar:
            errors.append("Missing MAGMOM for spin-polarized defect calculation")
        else:
            mags = parse_magmom_list(incar["MAGMOM"])
            if len(mags) != poscar["total_atoms"] or any(not math.isclose(m, 0.6, abs_tol=1e-6) for m in mags):
                errors.append(f"MAGMOM must have {poscar['total_atoms']} moments of 0.6, got len={len(mags)}")

        path_charge = infer_charge_from_path(calc_dir)
        if args.charge is not None and path_charge is not None and args.charge != path_charge:
            errors.append(f"--charge {args.charge} conflicts with charge {path_charge} in the working directory")
        charge = path_charge if path_charge is not None else args.charge
        if charge is None:
            errors.append("Could not infer defect charge q. Pass --charge to verify NELECT")
        elif charge != 0 and "NELECT" not in incar:
            errors.append(f"Missing NELECT for charge q={charge}")
        if len(potcar_meta) != len(poscar["species"]) or any(
            m["zval"] is None or not math.isfinite(m["zval"]) or m["zval"] <= 0 for m in potcar_meta
        ):
            errors.append("Cannot verify the electron count without a valid POTCAR ZVAL for each POSCAR species")
        elif charge is not None and "NELECT" in incar:
            n_neutral = sum(c * m["zval"] for c, m in zip(poscar["counts"], potcar_meta))
            expected_nelect = n_neutral - charge
            if not check_value_match(incar["NELECT"], expected_nelect):
                errors.append(f"NELECT={incar['NELECT']} != N_neutral - q = {expected_nelect} (N_neutral={n_neutral}, q={charge})")

        if kpoints["kind"] != "automatic" or kpoints["mesh"] != [1, 1, 1] or not all(abs(s) < 1e-9 for s in kpoints["shift"]) or not kpoints["mode"].startswith("g"):
            errors.append(f"Defect KPOINTS must be Gamma-centered 1x1x1 with zero shift, got {kpoints}")

    if args.stage == "unitcell_relax" and kpoints["kind"] == "automatic":
        if not kpoints["mode"].startswith("g"):
            errors.append(f"Unit-cell KPOINTS must be Gamma-centered, got {kpoints['mode']}")
        for idx, (n_i, a_i) in enumerate(zip(kpoints["mesh"], poscar["lengths"]), start=1):
            if n_i * a_i <= 30.0:
                errors.append(f"K-mesh N_{idx}*a_{idx} = {n_i}*{a_i:.3f} = {n_i*a_i:.3f} <= 30 A")

    try:
        warnings.extend(check_host_mesh(args.stage, calc_dir, kpoints, args.band_path_reference))
    except (OSError, ValueError) as exc:
        errors.append(f"KPOINTS validation: {exc}")

    if args.submit_script:
        errors.extend(check_submit_script(Path(args.submit_script)))

    return {
        "ok": len(errors) == 0,
        "calc_dir": str(calc_dir),
        "stage": args.stage,
        "atoms": poscar["total_atoms"],
        "species": poscar["species"],
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Pre-submission validation for DefectSkills VASP jobs.")
    ap.add_argument("calc_dir", help="Calculation working directory")
    ap.add_argument("--stage", required=True, choices=sorted(STAGE_RULES.keys()))
    ap.add_argument("--calc-root", default=None, help="Calculation root directory for path validation")
    ap.add_argument("--encut", type=float, default=None)
    ap.add_argument("--aexx", type=float, default=None)
    ap.add_argument("--lmaxmix", type=int, default=None)
    ap.add_argument("--charge", type=int, default=None)
    ap.add_argument("--molecular-reference", action="store_true",
                    help="Validate an elemental molecule in phase_diagram_relax (default: crystalline phase)")
    ap.add_argument("--optical-nedos", type=int, default=4000,
                    help="Confirmed optical frequency grid for dielectric_electronic (default: 4000)")
    ap.add_argument("--dos-nbands", type=int,
                    help="Reference DOS band count for an input-only optical check; must agree with available outputs")
    ap.add_argument("--submit-script", default=None)
    ap.add_argument("--band-path-reference", type=Path,
                    help="Trusted explicit sumo/SeeK-path KPOINTS in the band POSCAR basis")
    args = ap.parse_args()

    res = validate_dir(args)
    print(json.dumps(res, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
