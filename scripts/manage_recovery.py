#!/usr/bin/env python3
"""Manage DefectSkills relaxation continuations (continue_n) and restarts."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from _vasp_io import parse_incar, parse_poscar, sha256_file
from check_vasp_run import assess_run

CONT_RE = re.compile(r"^continue_([1-9]\d*)$")
OUTPUT_CLEANUP = ("OUTCAR", "vasprun.xml", "OSZICAR", "CONTCAR", "CHG", "CHGCAR", "WAVECAR", "EIGENVAL", "DOSCAR", "PROCAR", "LOCPOT", "IBZKPT", "PCDAT", "XDATCAR", "REPORT", "vaspout.h5")


def list_continuations(orig_dir: Path) -> list[tuple[int, Path]]:
    found: list[tuple[int, Path]] = []
    for p in orig_dir.iterdir():
        if p.is_dir():
            m = CONT_RE.match(p.name)
            if m:
                found.append((int(m.group(1)), p))
    return sorted(found, key=lambda x: x[0])


def set_incar_algo_all(incar_path: Path) -> bool:
    lines = incar_path.read_text(encoding="utf-8", errors="replace").splitlines()
    changed = False
    new_lines: list[str] = []
    found_algo = False
    for line in lines:
        stripped = line.split("#", 1)[0].split("!", 1)[0].strip()
        if stripped.upper().startswith("ALGO") and "=" in stripped:
            found_algo = True
            val = stripped.split("=", 1)[1].strip()
            if val.lower() == "normal":
                new_lines.append("ALGO = All")
                changed = True
            else:
                new_lines.append(line)
        else:
            new_lines.append(line)
    if not found_algo:
        new_lines.append("ALGO = All")
        changed = True
    incar_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    return changed


def cmd_continue(args: argparse.Namespace) -> int:
    orig_dir = Path(args.orig_dir).resolve()
    conts = list_continuations(orig_dir)
    source_dir = conts[-1][1] if conts else orig_dir
    next_idx = (conts[-1][0] + 1) if conts else 1
    next_dir = orig_dir / f"continue_{next_idx}"

    assessment = assess_run(source_dir, kind="relaxation")
    if assessment.get("verdict") == "complete":
        print(json.dumps({"ok": False, "error": f"{source_dir} already converged; continuation not needed"}))
        return 1
    if assessment.get("verdict") == "needs_restart_from_scratch":
        print(json.dumps({"ok": False, "error": f"{source_dir} requires restart from scratch, not continuation", "assessment": assessment}))
        return 1

    orig_poscar = parse_poscar(source_dir / "POSCAR")
    contcar_pos = parse_poscar(source_dir / "CONTCAR")
    if orig_poscar["species"] != contcar_pos["species"] or orig_poscar["counts"] != contcar_pos["counts"]:
        print(json.dumps({"ok": False, "error": "CONTCAR composition/atom-count mismatch against POSCAR"}))
        return 1
    if contcar_pos["volume"] <= 0:
        print(json.dumps({"ok": False, "error": "Invalid CONTCAR cell volume"}))
        return 1

    next_dir.mkdir(parents=False, exist_ok=False)
    for fname in ("INCAR", "KPOINTS", "POTCAR"):
        shutil.copy2(source_dir / fname, next_dir / fname)
    shutil.copy2(source_dir / "CONTCAR", next_dir / "POSCAR")

    print(json.dumps({
        "ok": True,
        "action": "continue",
        "source_dir": str(source_dir),
        "new_dir": str(next_dir),
        "contcar_sha256": sha256_file(source_dir / "CONTCAR"),
    }, indent=2))
    return 0


def cmd_restart_relax(args: argparse.Namespace) -> int:
    orig_dir = Path(args.orig_dir).resolve()
    calc_root = Path(args.calc_root).resolve()
    try:
        rel_orig = orig_dir.relative_to(calc_root)
    except ValueError:
        print(json.dumps({"ok": False, "error": f"{orig_dir} must be under calc_root {calc_root}"}))
        return 1

    conts = list_continuations(orig_dir)
    latest_dir = conts[-1][1] if conts else orig_dir
    if not args.force:
        assessment = assess_run(latest_dir, kind="relaxation")
        if assessment.get("verdict") != "needs_restart_from_scratch":
            print(json.dumps({"ok": False, "error": "Restart from scratch requires non-finite, solver error, or unreadable structure", "assessment": assessment}))
            return 1

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    slug = "_".join(rel_orig.parts)
    archive_root = calc_root / "scripts" / f"restart_archive_{slug}_{ts}"
    archive_root.mkdir(parents=True, exist_ok=False)

    attempts = [orig_dir] + [p for _, p in conts]
    archived: list[dict] = []
    for att in attempts:
        rel_att = att.relative_to(calc_root)
        dest_att = archive_root / rel_att
        dest_att.mkdir(parents=True, exist_ok=True)
        for p in sorted(att.iterdir()):
            if not p.is_file():
                continue
            if p.name in {"INCAR", "POSCAR", "KPOINTS", "POTCAR", "OUTCAR", "CONTCAR"} or p.name.endswith((".out", ".err", ".log")):
                src_sha = sha256_file(p)
                dest_file = dest_att / p.name
                shutil.copy2(p, dest_file)
                if sha256_file(dest_file) != src_sha:
                    print(json.dumps({"ok": False, "error": f"Archive checksum verification failed for {p}"}))
                    return 1
                archived.append({"src": str(p), "dest": str(dest_file), "sha256": src_sha})

    # Clean continuation folders and superseded outputs in orig_dir only after checksum verification
    for _, cdir in conts:
        shutil.rmtree(cdir)
    for fname in OUTPUT_CLEANUP:
        target = orig_dir / fname
        if target.is_file():
            target.unlink()

    incar_changed = set_incar_algo_all(orig_dir / "INCAR")
    print(json.dumps({
        "ok": True,
        "action": "restart_relax",
        "orig_dir": str(orig_dir),
        "archive_dir": str(archive_root),
        "archived_files": len(archived),
        "algo_changed_to_all": incar_changed,
    }, indent=2))
    return 0


def cmd_restart_nonrelax(args: argparse.Namespace) -> int:
    calc_dir = Path(args.calc_dir).resolve()
    if CONT_RE.match(calc_dir.name):
        print(json.dumps({"ok": False, "error": "Non-relaxation calculations must never use continue_n"}))
        return 1
    incar = parse_incar(calc_dir / "INCAR")
    algo = incar.get("ALGO", "Normal")
    if algo.lower() == "all":
        print(json.dumps({"ok": False, "error": "ALGO is already All; report failure to researcher without further changes"}))
        return 1
    changed = set_incar_algo_all(calc_dir / "INCAR")
    print(json.dumps({"ok": True, "action": "restart_nonrelax", "calc_dir": str(calc_dir), "algo_changed_to_all": changed}))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="DefectSkills continuation and restart manager.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("continue", help="Create next continue_n directory from latest relaxation attempt.")
    sp.add_argument("orig_dir", help="Original relaxation directory (e.g. unitcell/relax_2 or defect/relaxation/.../charge_0)")
    sp.set_defaults(func=cmd_continue)

    sp = sub.add_parser("restart-relax", help="Archive attempts under scripts/ and prepare original dir for restart.")
    sp.add_argument("orig_dir", help="Original relaxation directory")
    sp.add_argument("--calc-root", required=True, help="Calculation root directory")
    sp.add_argument("--force", action="store_true", help="Skip diagnostic verdict check")
    sp.set_defaults(func=cmd_restart_relax)

    sp = sub.add_parser("restart-nonrelax", help="Switch ALGO=Normal -> All in place for static/DOS/band/dielectric.")
    sp.add_argument("calc_dir", help="Original non-relaxation calculation directory")
    sp.set_defaults(func=cmd_restart_nonrelax)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
