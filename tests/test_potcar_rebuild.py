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
        self.assertEqual(json.loads(result.stdout)["ok"], expected_status == 0)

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
