#!/usr/bin/env python3
"""Unit tests for DefectSkills deterministic Python CLI helpers."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"


def make_poscar(path: Path, species: list[str], counts: list[int], lattice_a: float = 10.0) -> None:
    lines = [
        "test structure",
        "1.0",
        f"  {lattice_a:.6f} 0.0 0.0",
        f"  0.0 {lattice_a:.6f} 0.0",
        f"  0.0 0.0 {lattice_a:.6f}",
        " ".join(species),
        " ".join(str(c) for c in counts),
        "Direct",
    ]
    total = sum(counts)
    for i in range(total):
        frac = (i + 0.5) / max(total, 1)
        lines.append(f"  {frac:.6f} {frac:.6f} {frac:.6f}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_fake_potcar_dataset(root: Path, ds_name: str, titel: str, zval: float, enmax: float) -> Path:
    ds_dir = root / ds_name
    ds_dir.mkdir(parents=True, exist_ok=True)
    p = ds_dir / "POTCAR"
    content = (
        f"  PAW_PBE {ds_name}\n"
        f"   {zval:.6f}\n"
        f"   TITEL  = {titel}\n"
        f"   ENMAX  =  {enmax:.3f}\n"
        f"   ZVAL   =  {zval:.3f}\n"
        f" End of Dataset\n"
    )
    p.write_bytes(content.encode("utf-8"))
    return p


def make_outcar(
    path: Path,
    energy: float = -100.123456,
    max_f: float = 0.005,
    ionic_conv: bool = True,
    normal_exit: bool = True,
    elec_step: int = 12,
    nelm: int = 60,
    de: float = 1e-7,
    extra: str = "",
) -> None:
    lines = [
        f"   NELM   =    {nelm};   EDIFF  = 1.0E-06",
        "   Iteration      1(  1)",
        f"DAV:   {elec_step}    {energy:.8E}   {de:.8E}   -1.0E-08   100   0.1E-01",
        " POSITION                                       TOTAL-FORCE (eV/Angst)",
        " -----------------------------------------------------------------------------------",
        f"      0.00000      0.00000      0.00000         {max_f:.6f}      0.000000      0.000000",
        " -----------------------------------------------------------------------------------",
        f"  free  energy   TOTEN  =       {energy:.8f} eV",
        f"  energy  without entropy=      {energy:.8f}  energy(sigma->0) =      {energy:.8f}",
    ]
    if ionic_conv:
        lines.append(" reached required accuracy - stopping structural energy minimisation")
    if extra:
        lines.append(extra)
    if normal_exit:
        lines.append(" General timing and accounting informations for this job:")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_vasprun(path: Path, energy: float = -100.123456) -> None:
    xml = (
        "<modeling><calculation><energy>"
        f'<i name="e_0_energy">{energy:.8f}</i>'
        "</energy></calculation></modeling>\n"
    )
    path.write_text(xml, encoding="utf-8")


class HelperTests(unittest.TestCase):
    def run_cli(self, script: str, *args: str, check: bool = True) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / script), *args],
            capture_output=True,
            text=True,
        )
        if check and proc.returncode != 0:
            self.fail(f"{script} failed ({proc.returncode}): {proc.stdout}\n{proc.stderr}")
        return proc.returncode, json.loads(proc.stdout)

    def test_build_potcar_byte_exact(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            potlib = root / "potlib"
            p_ba = make_fake_potcar_dataset(potlib, "Ba_sv", "PAW_PBE Ba_sv 06Sep2000", 10.0, 187.2)
            p_p = make_fake_potcar_dataset(potlib, "P", "PAW_PBE P 06Sep2000", 5.0, 255.0)

            calc = root / "calc"
            calc.mkdir()
            poscar = calc / "POSCAR"
            make_poscar(poscar, ["Ba", "P"], [1, 2])

            _, res = self.run_cli(
                "build_potcar.py",
                "--poscar", str(poscar),
                "--potcar-dir", str(potlib),
                "--map", "Ba=Ba_sv", "P=P",
            )
            self.assertTrue(res["ok"])
            self.assertEqual((calc / "POTCAR").read_bytes(), p_ba.read_bytes() + p_p.read_bytes())

            _, ver = self.run_cli(
                "build_potcar.py",
                "--poscar", str(poscar),
                "--potcar-dir", str(potlib),
                "--map", "Ba=Ba_sv", "P=P",
                "--verify-only",
            )
            self.assertTrue(ver["ok"])

    def test_presubmit_check_defect_relax_and_nelect(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            croot = Path(td) / "BaCd2P2"
            potlib = Path(td) / "potlib"
            make_fake_potcar_dataset(potlib, "Ba_sv", "PAW_PBE Ba_sv 06Sep2000", 10.0, 187.2)
            make_fake_potcar_dataset(potlib, "P", "PAW_PBE P 06Sep2000", 5.0, 255.0)

            rdir = croot / "defect" / "relaxation" / "vac_1_P" / "charge_1"
            rdir.mkdir(parents=True)
            make_poscar(rdir / "POSCAR", ["Ba", "P"], [1, 1])  # N_neutral = 10 + 5 = 15, q=1 => NELECT=14
            self.run_cli("build_potcar.py", "--poscar", str(rdir / "POSCAR"), "--potcar-dir", str(potlib), "--map", "Ba=Ba_sv", "P=P")
            (rdir / "KPOINTS").write_text("Gamma only\n0\nGamma\n1 1 1\n0 0 0\n", encoding="utf-8")
            (rdir / "INCAR").write_text(
                "\n".join([
                    "ENCUT = 400",
                    "PREC = Accurate",
                    "ISTART = 0",
                    "ICHARG = 2",
                    "EDIFF = 1E-5",
                    "EDIFFG = -0.01",
                    "IBRION = 2",
                    "NSW = 200",
                    "ISIF = 2",
                    "ISMEAR = 0",
                    "SIGMA = 0.05",
                    "LREAL = Auto",
                    "PRECFOCK = Fast",
                    "LASPH = True",
                    "LMAXMIX = 4",
                    "ISPIN = 2",
                    "ISYM = 0",
                    "MAGMOM = 2*0.6",
                    "NELECT = 14",
                    "LHFCALC = True",
                    "HFSCREEN = 0.2",
                    "AEXX = 0.25",
                    "LWAVE = False",
                    "LCHARG = False",
                ]) + "\n",
                encoding="utf-8",
            )
            sub_sh = croot / "scripts" / "sub.sh"
            sub_sh.parent.mkdir(parents=True, exist_ok=True)
            sub_sh.write_text("#!/bin/bash\n#SBATCH -A m1234\n#SBATCH -q regular\n#SBATCH -t 04:00:00\nsrun vasp_gam\n", encoding="utf-8")

            _, res = self.run_cli(
                "presubmit_check.py", str(rdir),
                "--stage", "defect_relax",
                "--calc-root", str(croot),
                "--encut", "400",
                "--aexx", "0.25",
                "--lmaxmix", "4",
                "--submit-script", str(sub_sh),
            )
            self.assertTrue(res["ok"], res)

            # Wrong NELECT should fail
            (rdir / "INCAR").write_text((rdir / "INCAR").read_text().replace("NELECT = 14", "NELECT = 16"), encoding="utf-8")
            rc, bad = self.run_cli("presubmit_check.py", str(rdir), "--stage", "defect_relax", "--calc-root", str(croot), check=False)
            self.assertEqual(rc, 1)
            self.assertFalse(bad["ok"])

    def test_recovery_continue_and_restart_and_audit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            croot = Path(td) / "BaCd2P2"
            potlib = Path(td) / "potlib"
            make_fake_potcar_dataset(potlib, "P", "PAW_PBE P 06Sep2000", 5.0, 255.0)

            bulk_r = croot / "defect" / "relaxation" / "bulk"
            bulk_r.mkdir(parents=True)
            make_poscar(bulk_r / "POSCAR", ["P"], [2])
            make_poscar(bulk_r / "CONTCAR", ["P"], [2])
            self.run_cli("build_potcar.py", "--poscar", str(bulk_r / "POSCAR"), "--potcar-dir", str(potlib))
            (bulk_r / "KPOINTS").write_text("G\n0\nGamma\n1 1 1\n0 0 0\n", encoding="utf-8")
            (bulk_r / "INCAR").write_text("ALGO = Normal\nIBRION = 2\nNSW = 200\n", encoding="utf-8")

            # Unconverged ionic run -> continue_1
            make_outcar(bulk_r / "OUTCAR", max_f=0.05, ionic_conv=False, normal_exit=False)
            _, cont = self.run_cli("manage_recovery.py", "continue", str(bulk_r))
            self.assertTrue(cont["ok"])
            c1 = bulk_r / "continue_1"
            self.assertTrue((c1 / "POSCAR").is_file())

            # Now simulate solver error in continue_1 -> restart-relax archives under scripts/ and switches ALGO=All
            make_outcar(c1 / "OUTCAR", normal_exit=False, extra="EDDDAV: Call to ZHEGV failed")
            _, rst = self.run_cli("manage_recovery.py", "restart-relax", str(bulk_r), "--calc-root", str(croot))
            self.assertTrue(rst["ok"])
            self.assertTrue(rst["algo_changed_to_all"])
            self.assertFalse(c1.exists())
            self.assertTrue(Path(rst["archive_dir"]).is_dir())
            self.assertIn("ALGO = All", (bulk_r / "INCAR").read_text())

            # Converge bulk_r and create matching bulk static, then audit
            make_poscar(bulk_r / "CONTCAR", ["P"], [2])
            make_outcar(bulk_r / "OUTCAR", energy=-10.5, max_f=0.002, ionic_conv=True, normal_exit=True)

            bulk_s = croot / "defect" / "static" / "bulk"
            bulk_s.mkdir(parents=True)
            (bulk_s / "POSCAR").write_bytes((bulk_r / "CONTCAR").read_bytes())
            (bulk_s / "POTCAR").write_bytes((bulk_r / "POTCAR").read_bytes())
            (bulk_s / "KPOINTS").write_bytes((bulk_r / "KPOINTS").read_bytes())
            (bulk_s / "INCAR").write_text("ENCUT = 400\nPREC = Accurate\nEDIFF = 1E-6\nLHFCALC = True\nHFSCREEN = 0.2\nAEXX = 0.25\nISPIN = 2\nISYM = 0\nLREAL = False\nLORBIT = 11\nLVHAR = True\nSIGMA = 0.01\n", encoding="utf-8")
            make_outcar(bulk_s / "OUTCAR", energy=-10.500001, ionic_conv=False, normal_exit=True)
            make_vasprun(bulk_s / "vasprun.xml", energy=-10.500001)

            _, audit = self.run_cli("audit_statics.py", str(croot))
            self.assertTrue(audit["ok"], audit)
            self.assertEqual(audit["checked_statics"], 1)


if __name__ == "__main__":
    unittest.main()
