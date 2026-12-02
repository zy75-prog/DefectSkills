#!/usr/bin/env python3
"""Shared stdlib-only VASP file parsers and validation utilities for DefectSkills."""

from __future__ import annotations

import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ENERGY_RE = re.compile(r"energy\(sigma->0\)\s*=\s*([-+]?\d+(?:\.\d+)?(?:[EeDd][-+]?\d+)?)")
NELM_RE = re.compile(r"\bNELM\s*=\s*(\d+)")
EDIFF_RE = re.compile(r"\bEDIFF\s*=\s*([-+]?\d+(?:\.\d+)?(?:[EeDd][-+]?\d+)?)")
TITEL_RE = re.compile(r"^\s*TITEL\s*=\s*(.+?)\s*$", re.MULTILINE)
ZVAL_RE = re.compile(r"ZVAL\s*=\s*([-+]?\d+(?:\.\d+)?)")
ENMAX_RE = re.compile(r"ENMAX\s*=\s*([-+]?\d+(?:\.\d+)?)")
NELECT_RE = re.compile(r"NELECT\s*=\s*([-+]?\d+(?:\.\d+)?)")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def dump_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def parse_vasp_bool(raw: str) -> bool | str:
    norm = raw.strip().strip(".").lower()
    if norm in {"t", "true"}:
        return True
    if norm in {"f", "false"}:
        return False
    return raw.strip()


def parse_incar(path: Path) -> dict[str, str]:
    """Parse INCAR tags into an upper-cased key -> raw string dict."""
    tags: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.split("#", 1)[0].split("!", 1)[0].strip()
        if not line:
            continue
        for stmt in line.split(";"):
            stmt = stmt.strip()
            if "=" not in stmt:
                continue
            k, v = stmt.split("=", 1)
            tags[k.strip().upper()] = v.strip()
    return tags


def parse_magmom_list(raw: str) -> list[float]:
    vals: list[float] = []
    for tok in raw.split():
        if "*" in tok:
            cnt_s, val_s = tok.split("*", 1)
            vals.extend([float(val_s)] * int(cnt_s))
        else:
            vals.append(float(tok))
    return vals


def parse_poscar(path: Path) -> dict[str, Any]:
    """Parse VASP 5 POSCAR/CONTCAR geometry, species, counts, and volume."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if len(lines) < 9:
        raise ValueError(f"POSCAR/CONTCAR too short ({len(lines)} lines): {path}")

    scale = float(lines[1].split()[0])
    lattice = [[float(x) for x in lines[i].split()[:3]] for i in range(2, 5)]
    if scale < 0:
        target_vol = -scale
        det = abs(_det3(lattice))
        if det <= 0:
            raise ValueError("Degenerate lattice determinant")
        factor = (target_vol / det) ** (1.0 / 3.0)
    else:
        factor = scale
    lattice = [[c * factor for c in row] for row in lattice]
    vol = abs(_det3(lattice))
    lengths = [math.sqrt(sum(c * c for c in row)) for row in lattice]

    species = lines[5].split()
    try:
        counts = [int(x) for x in lines[6].split()]
    except ValueError as exc:
        raise ValueError(f"Expected VASP5 species names on line 6 of {path}") from exc
    if len(species) != len(counts) or not species:
        raise ValueError(f"Species/count mismatch in {path}: {species} vs {counts}")

    idx = 7
    if lines[idx].strip().lower().startswith("s"):
        idx += 1
    coord_mode = lines[idx].strip().lower()
    idx += 1

    total_atoms = sum(counts)
    if len(lines) < idx + total_atoms:
        raise ValueError(f"Expected {total_atoms} coordinates in {path}, found {len(lines) - idx}")

    coords: list[list[float]] = []
    for row_line in lines[idx : idx + total_atoms]:
        parts = row_line.split()[:3]
        if len(parts) < 3:
            raise ValueError(f"Incomplete coordinate line in {path}: {row_line!r}")
        xyz = [float(x) for x in parts]
        if not all(math.isfinite(x) for x in xyz):
            raise ValueError(f"Non-finite coordinate in {path}: {xyz}")
        coords.append(xyz)

    return {
        "species": species,
        "counts": counts,
        "total_atoms": total_atoms,
        "lattice": lattice,
        "lengths": lengths,
        "volume": vol,
        "coord_mode": coord_mode,
        "coords": coords,
    }


def _det3(m: list[list[float]]) -> float:
    return (
        m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
        - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
        + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
    )


def potcar_element(titel: str) -> str | None:
    """Read the element from a TITEL dataset label such as Ba_sv or H.5."""
    fields = titel.split()
    if len(fields) < 2:
        return None
    element = re.match(r"([A-Z][a-z]?)(?=$|[._0-9])", fields[1])
    return element.group(1) if element else None


def parse_potcar_metadata(path: Path) -> list[dict[str, Any]]:
    """Extract per-species TITEL, ZVAL, and ENMAX from a POTCAR file."""
    text = path.read_text(encoding="utf-8", errors="replace")
    records = text.split("End of Dataset")
    entries: list[dict[str, Any]] = []
    for rec in records:
        if "TITEL" not in rec:
            continue
        titel_m = TITEL_RE.search(rec)
        zval_m = ZVAL_RE.search(rec)
        enmax_m = ENMAX_RE.search(rec)
        entries.append(
            {
                "titel": titel_m.group(1).strip() if titel_m else None,
                "zval": float(zval_m.group(1)) if zval_m else None,
                "enmax": float(enmax_m.group(1)) if enmax_m else None,
            }
        )
    return entries


def parse_kpoints(path: Path) -> dict[str, Any]:
    # The first physical line is a comment (possibly empty). IBZKPT may also
    # have a tetrahedron section after its declared number of points.
    content = path.read_text(encoding="utf-8", errors="replace").splitlines()[1:]
    lines = [line.strip() for line in content if line.strip()]
    if len(lines) < 3:
        raise ValueError(f"KPOINTS file too short: {path}")
    n_kpts = int(lines[0].split()[0])
    mode = lines[1].lower()
    if n_kpts == 0:
        if not mode.startswith(("g", "m")):
            raise ValueError(f"Expected a Gamma or Monkhorst-Pack regular mesh in {path}")
        mesh = [int(x) for x in lines[2].split()[:3]]
        shift = [float(x) for x in lines[3].split()[:3]] if len(lines) > 3 else [0., 0., 0.]
        if len(mesh) != 3 or min(mesh) < 1 or len(shift) != 3 or not all(map(math.isfinite, shift)):
            raise ValueError(f"Invalid KPOINTS mesh dimensions or shift in {path}")
        return {"kind": "automatic", "mode": mode, "mesh": mesh, "shift": shift}
    if mode.startswith("l"):
        raise ValueError(f"Line-mode KPOINTS cannot supply the weighted mesh required in {path}")
    if n_kpts < 1 or len(lines) - 2 < n_kpts:
        raise ValueError(f"KPOINTS count does not match the available points in {path}")
    points = []
    for row in lines[2:2 + n_kpts]:
        fields = [float(v.replace("D", "E").replace("d", "e")) for v in row.split()[:4]]
        if len(fields) != 4 or not all(map(math.isfinite, fields)) or fields[3] < 0:
            raise ValueError(f"Expected three finite coordinates and a nonnegative weight in {path}")
        points.append((tuple(fields[:3]), fields[3]))
    return {"kind": "explicit", "mode": mode, "count": n_kpts, "points": points}


def parse_vasprun_energy(path: Path) -> float | None:
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError:
        return None
    calc = root.findall("calculation")
    if not calc:
        return None
    last = calc[-1]
    energy_el = last.find("energy")
    if energy_el is None:
        return None
    for child in energy_el.findall("i"):
        if child.attrib.get("name") == "e_0_energy" and child.text:
            return float(child.text.strip())
    return None
