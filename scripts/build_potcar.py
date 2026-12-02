#!/usr/bin/env python3
"""Construct and byte-verify VASP POTCAR files in POSCAR species order."""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import sys
import tempfile
from pathlib import Path

from _vasp_io import ENMAX_RE, ZVAL_RE, parse_poscar, potcar_element, sha256_bytes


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


def source_metadata(raw: bytes, source: Path, species: str) -> dict:
    """Validate the single PAW record whose original bytes will be copied."""
    text = raw.decode("utf-8", errors="replace")
    records = re.split(r"^[ \t]*End of Dataset[ \t]*\r?$", text, flags=re.MULTILINE)
    if len(records) != 2 or records[1].strip():
        raise ValueError(f"Expected one complete POTCAR dataset in {source}")
    titles = re.findall(r"^[ \t]*TITEL[ \t]*=[ \t]*([^\r\n]*)", records[0], flags=re.MULTILINE)
    if len(titles) != 1:
        raise ValueError(f"Expected one TITEL in {source}")
    titel = titles[0].strip()
    if potcar_element(titel) != species:
        raise ValueError(f"POTCAR TITEL in {source} does not identify POSCAR element {species}")
    zval = ZVAL_RE.search(records[0])
    enmax = ENMAX_RE.search(records[0])
    return {
        "titel": titel,
        "zval": float(zval[1]) if zval else None,
        "enmax": float(enmax[1]) if enmax else None,
    }


def build_expected_bytes(poscar_path: Path, potcar_root: Path, overrides: dict[str, str]) -> tuple[bytes, list[dict]]:
    poscar = parse_poscar(poscar_path)
    chunks: list[bytes] = []
    sources: list[dict] = []
    for sp in poscar["species"]:
        src = resolve_dataset(potcar_root, sp, overrides)
        raw = src.read_bytes()
        chunks.append(raw)
        metadata = source_metadata(raw, src, sp)
        sources.append(
            {
                "species": sp,
                "dataset": overrides.get(sp, sp),
                "source_path": str(src),
                "bytes": len(raw),
                "sha256": sha256_bytes(raw),
                "metadata": metadata,
            }
        )
    return b"".join(chunks), sources


def protect_source_library(output: Path, library: Path, sources: list[dict]) -> None:
    # Check both the requested path and the physical directory in which replace()
    # will operate. Either can be inside the library when directories are linked.
    destination = output.parent.resolve() / output.name
    parent_stats = [p.stat() for p in set(output.parents) | set(destination.parents)]
    library_stat = library.stat()
    if any(os.path.samestat(parent, library_stat) for parent in parent_stats):
        raise ValueError(f"Output must be outside the source POTCAR library: {output}")

    # Either supported layout (library/<dataset> or library/<dataset>/POTCAR)
    # can link to a backing store. Check even unused datasets, using only
    # directory/link metadata. Never recursively walk a shared library.
    source_entries = {Path(source["source_path"]) for source in sources}
    with os.scandir(library) as datasets:
        for dataset in datasets:
            if dataset.is_dir():
                if dataset.is_symlink() and any(os.path.samestat(p, dataset.stat()) for p in parent_stats):
                    raise ValueError(f"Output is inside a linked POTCAR library directory: {output}")
                potcar = Path(dataset.path) / "POTCAR"
                if potcar.is_symlink():
                    source_entries.add(potcar)
            elif dataset.is_symlink():
                source_entries.add(Path(dataset.path))

    # Protect the actual file and each intermediate file link. Distinct hard
    # links in a calculation remain safe because replacement is atomic.
    checked = set()
    for entry in source_entries:
        while True:
            physical_entry = entry.parent.resolve() / entry.name
            if physical_entry in checked:
                break
            checked.add(physical_entry)
            if physical_entry == destination or (
                    entry.name.casefold() == output.name.casefold() and output.exists() and entry.exists()
                    and entry.parent.samefile(output.parent) and entry.samefile(output)):
                raise ValueError(f"Output would replace a source POTCAR dataset or its link: {output}")
            if not entry.is_symlink():
                break
            entry = entry.parent / entry.readlink()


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

    try:
        return run(args)
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 1


def run(args: argparse.Namespace) -> int:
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

    protect_source_library(out_path, potcar_root, sources)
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
