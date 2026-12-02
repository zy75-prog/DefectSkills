#!/usr/bin/env python3
"""Construct and byte-verify VASP POTCAR files in POSCAR species order."""

from __future__ import annotations

import argparse
import json
import stat
import sys
import tempfile
from pathlib import Path

from _vasp_io import parse_poscar, parse_potcar_metadata, sha256_bytes


def resolve_dataset(potcar_root: Path, species: str, overrides: dict[str, str]) -> Path:
    ds_name = overrides.get(species, species)
    candidates = [
        potcar_root / ds_name / "POTCAR",
        potcar_root / ds_name,
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"POTCAR dataset not found for species {species!r} under {potcar_root} (tried {ds_name})")


def parse_map_args(items: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"Expected SPECIES=DATASET, got {item!r}")
        sp, ds = item.split("=", 1)
        mapping[sp.strip()] = ds.strip()
    return mapping


def build_expected_bytes(poscar_path: Path, potcar_root: Path, overrides: dict[str, str]) -> tuple[bytes, list[dict]]:
    poscar = parse_poscar(poscar_path)
    chunks: list[bytes] = []
    sources: list[dict] = []
    for sp in poscar["species"]:
        src = resolve_dataset(potcar_root, sp, overrides)
        raw = src.read_bytes()
        chunks.append(raw)
        meta = parse_potcar_metadata(src)
        sources.append(
            {
                "species": sp,
                "dataset": overrides.get(sp, sp),
                "source_path": str(src),
                "bytes": len(raw),
                "sha256": sha256_bytes(raw),
                "metadata": meta[0] if meta else {},
            }
        )
    return b"".join(chunks), sources


def write_verified_potcar(output: Path, expected: bytes) -> bool:
    try:
        mode = output.stat().st_mode
    except FileNotFoundError:
        mode = None
    if mode is not None:
        if not stat.S_ISREG(mode):
            raise OSError(f"Expected a regular POTCAR file: {output}")
        if output.read_bytes() == expected:
            return True  # Keep an already correct shared POTCAR linked.

    # Stage on the destination filesystem. Replacing the directory entry leaves
    # other hard links and the targets of symbolic links untouched.
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".potcar-") as staging:
        candidate = Path(staging) / "POTCAR"
        candidate.write_bytes(expected)
        if candidate.read_bytes() != expected:
            return False
        if mode is not None:
            candidate.chmod(mode & 0o777)
        candidate.replace(output)
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description="Concatenate and byte-verify VASP POTCAR from POSCAR species order.")
    ap.add_argument("--poscar", required=True, help="Path to POSCAR")
    ap.add_argument("--potcar-dir", required=True, help="Root path to licensed PBE PAW POTCAR library")
    ap.add_argument("--output", default=None, help="Output POTCAR path (defaults to sibling of POSCAR)")
    ap.add_argument("--map", nargs="*", default=[], help="Species-to-dataset overrides, e.g. Ba=Ba_sv P=P")
    ap.add_argument("--verify-only", action="store_true", help="Verify existing POTCAR without writing")
    args = ap.parse_args()

    poscar_path = Path(args.poscar).absolute()
    potcar_root = Path(args.potcar_dir).resolve()
    out_path = Path(args.output).absolute() if args.output else poscar_path.with_name("POTCAR")
    overrides = parse_map_args(args.map)

    expected_bytes, sources = build_expected_bytes(poscar_path, potcar_root, overrides)
    expected_sha = sha256_bytes(expected_bytes)

    if args.verify_only:
        if not out_path.is_file():
            print(json.dumps({"ok": False, "error": f"POTCAR missing: {out_path}"}))
            return 1
        actual = out_path.read_bytes()
        ok = actual == expected_bytes
        print(json.dumps({
            "ok": ok,
            "potcar": str(out_path),
            "expected_bytes": len(expected_bytes),
            "actual_bytes": len(actual),
            "expected_sha256": expected_sha,
            "actual_sha256": sha256_bytes(actual),
            "sources": sources,
        }, indent=2))
        return 0 if ok else 1

    verified = write_verified_potcar(out_path, expected_bytes)
    print(json.dumps({
        "ok": verified,
        "potcar": str(out_path),
        "bytes": len(expected_bytes),
        "sha256": expected_sha,
        "sources": sources,
    }, indent=2))
    return 0 if verified else 1


if __name__ == "__main__":
    sys.exit(main())
