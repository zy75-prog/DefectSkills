"""Regression tests for rebuilding shared POTCAR files in a calculation tree."""

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_helpers import SCRIPTS_DIR, make_fake_potcar_dataset, make_poscar


class PotcarRebuildTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.calc = root / "calc"
        self.sibling = root / "sibling"
        self.calc.mkdir()
        self.sibling.mkdir()
        self.library = root / "library"
        self.source = make_fake_potcar_dataset(self.library, "P", "PAW_PBE P", 5, 255)
        self.poscar = self.calc / "POSCAR"
        make_poscar(self.poscar, ["P"], [1])
        self.output = self.calc / "POTCAR"

    def run_builder(self, *options, expected_status=0):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "build_potcar.py"),
             "--poscar", str(self.poscar), "--potcar-dir", str(self.library), *options],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, expected_status, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["ok"], expected_status == 0)
        return report

    def test_writes_under_source_library_are_rejected(self):
        cd = make_fake_potcar_dataset(self.library, "Cd", "PAW_PBE Cd", 12, 270)
        make_poscar(self.poscar, ["P", "Cd"], [1, 1])
        before = self.source.read_bytes()
        alias = self.calc / "p-library"
        alias.symlink_to(self.source.parent, target_is_directory=True)
        for destination in (self.source, alias / "POTCAR", self.library / "combined"):
            with self.subTest(destination=destination):
                self.run_builder("--output", str(destination), expected_status=1)
                self.assertEqual(self.source.read_bytes(), before)
        self.assertFalse((self.library / "combined").exists())
        self.run_builder()
        self.assertEqual(self.output.read_bytes(), before + cd.read_bytes())

    def test_symlinked_dataset_outside_library_is_protected(self):
        external = self.sibling / "P.dat"
        self.source.rename(external)
        alias = self.sibling / "P.link"
        alias.symlink_to(external)
        self.source.symlink_to(alias)
        make_fake_potcar_dataset(self.library, "Cd", "PAW_PBE Cd", 12, 270)
        make_poscar(self.poscar, ["P", "Cd"], [1, 1])
        before = external.read_bytes()
        for destination in (external, alias):
            with self.subTest(destination=destination):
                self.run_builder("--output", str(destination), expected_status=1)
                self.assertEqual(self.source.read_bytes(), before)

    def test_unselected_flat_or_nested_library_link_protects_its_backing_file(self):
        external = make_fake_potcar_dataset(self.sibling, "Cd", "PAW_PBE Cd", 12, 270)
        before = external.read_bytes()
        flat = self.library / "Cd"
        species_dir = self.library / "Cd_sv"
        species_dir.mkdir()
        for link in (flat, species_dir / "POTCAR"):
            with self.subTest(link=link):
                link.symlink_to(external)
                self.run_builder("--output", str(external), expected_status=1)
                self.assertEqual(external.read_bytes(), before)
                link.unlink()

    def test_unselected_symlinked_species_directory_is_read_only(self):
        external = make_fake_potcar_dataset(self.sibling, "Cd", "PAW_PBE Cd", 12, 270)
        before = external.read_bytes()
        (self.library / "Cd").symlink_to(external.parent, target_is_directory=True)
        self.run_builder("--output", str(external), expected_status=1)
        self.assertEqual(external.read_bytes(), before)
        unused_path = external.parent / "assembled"
        self.run_builder("--output", str(unused_path), expected_status=1)
        self.assertFalse(unused_path.exists())

    def test_single_source_can_be_verified_in_place_and_shared_by_calculations(self):
        self.run_builder("--verify-only", "--output", str(self.source))
        os.link(self.source, self.output)
        self.run_builder()
        self.assertTrue(self.source.samefile(self.output))
        before = self.source.read_bytes()
        cd = make_fake_potcar_dataset(self.library, "Cd", "PAW_PBE Cd", 12, 270)
        make_poscar(self.poscar, ["P", "Cd"], [1, 1])
        self.run_builder()
        self.assertEqual(self.source.read_bytes(), before)
        self.assertEqual(self.output.read_bytes(), before + cd.read_bytes())

    def test_wrong_element_fails_build_and_verify_even_if_bytes_match(self):
        cd = make_fake_potcar_dataset(self.library, "Cd", "PAW_PBE Cd", 12, 270)
        self.output.write_bytes(cd.read_bytes())
        for flags in ((), ("--verify-only",)):
            with self.subTest(flags=flags):
                report = self.run_builder("--map", "P=Cd", *flags, expected_status=1)
                self.assertIn("TITEL", report["error"])
                self.assertEqual(self.output.read_bytes(), cd.read_bytes())

    def test_variant_label_matches_the_same_element_in_build_and_precheck(self):
        # Both commands should interpret the element in the same way.
        make_fake_potcar_dataset(self.library, "H.5", "PAW_PBE H.5", 0.5, 250)
        self.calc = self.calc / "unitcell" / "relax_1"
        self.calc.mkdir(parents=True)
        self.poscar = self.calc / "POSCAR"
        make_poscar(self.poscar, ["H"], [2])
        self.run_builder("--map", "H=H.5")
        (self.calc / "KPOINTS").write_text("Mesh\n0\nGamma\n4 4 4\n0 0 0\n")
        (self.calc / "INCAR").write_text(
            "ISTART=0; ICHARG=2; PREC=Accurate; LASPH=T; ISIF=3; IBRION=2; NSW=200\n"
            "EDIFFG=-0.01; EDIFF=1e-6; ISMEAR=0; SIGMA=0.01; LWAVE=F; LCHARG=F\n"
            "LHFCALC=T; HFSCREEN=0.2; ENCUT=400\n"
        )
        check = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "presubmit_check.py"), str(self.calc),
             "--calc-root", str(self.calc.parents[1]), "--stage", "unitcell_relax"],
            capture_output=True, text=True,
        )
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

    def test_invalid_source_record_preserves_existing_output(self):
        valid = self.source.read_bytes()
        self.output.write_bytes(b"previous calculation input\n")
        for malformed in (valid + valid, valid.replace(b"End of Dataset", b""),
                          valid.replace(b"   TITEL", b"   ignored"), valid + b"incomplete second record"):
            with self.subTest(malformed=malformed):
                self.source.write_bytes(malformed)
                self.run_builder(expected_status=1)
                self.assertEqual(self.output.read_bytes(), b"previous calculation input\n")

    def test_rebuilding_preserves_hard_linked_sibling_and_permissions(self):
        shared = self.sibling / "POTCAR"
        shared.write_bytes(b"previous dataset\n")
        shared.chmod(0o640)
        os.link(shared, self.output)

        self.run_builder("--verify-only", expected_status=1)
        self.assertTrue(shared.samefile(self.output))
        self.run_builder()
        self.assertEqual(shared.read_bytes(), b"previous dataset\n")
        self.assertFalse(shared.samefile(self.output))
        self.assertEqual(self.output.read_bytes(), self.source.read_bytes())
        self.assertEqual(stat.S_IMODE(self.output.stat().st_mode), 0o640)
        self.run_builder("--verify-only")

    def test_rebuilding_identical_potcar_keeps_existing_hard_link(self):
        shared = self.sibling / "POTCAR"
        shared.write_bytes(self.source.read_bytes())
        os.link(shared, self.output)
        self.run_builder()
        self.assertTrue(shared.samefile(self.output))

    def test_failed_verification_preserves_the_output_and_removes_staging(self):
        with patch.object(sys, "path", [str(SCRIPTS_DIR), *sys.path]):
            from build_potcar import write_verified_potcar

        self.output.write_bytes(b"previous dataset\n")
        original_write = Path.write_bytes
        with patch.object(Path, "write_bytes", lambda path, data: original_write(path, data[:-1])):
            self.assertFalse(write_verified_potcar(self.output, self.source.read_bytes()))
        self.assertEqual(self.output.read_bytes(), b"previous dataset\n")
        self.assertEqual(set(self.calc.iterdir()), {self.output, self.poscar})

    def test_rebuilding_replaces_output_symlink_without_writing_its_target(self):
        for explicit_output in (False, True):
            with self.subTest(explicit_output=explicit_output):
                target = self.sibling / "POTCAR"
                target.write_bytes(b"previous dataset\n")
                output = self.calc / "explicit.POTCAR" if explicit_output else self.output
                output.symlink_to(target)
                args = ["--output", str(output)] if explicit_output else []
                self.run_builder(*args)
                self.assertEqual(target.read_bytes(), b"previous dataset\n")
                self.assertFalse(output.is_symlink())
                self.assertEqual(output.read_bytes(), self.source.read_bytes())

    def test_symlinked_poscar_keeps_default_output_in_calculation(self):
        source_poscar = self.sibling / "POSCAR"
        self.poscar.rename(source_poscar)
        self.poscar.symlink_to(source_poscar)
        self.run_builder()
        self.assertTrue(self.output.is_file())
        self.assertFalse((self.sibling / "POTCAR").exists())
