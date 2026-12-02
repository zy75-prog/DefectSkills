"""Host mesh checks through the pre-submission CLI using synthetic VASP files."""

import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_helpers import SCRIPTS_DIR, make_poscar


def grid(dimensions, mode="Gamma", shift="0 0 0"):
    return f"Mesh\n0\n{mode}\n{dimensions}\n{shift}\n"


def explicit(rows, mode="Reciprocal"):
    return f"Points\n{len(rows)}\n{mode}\n" + "\n".join(rows) + "\n"


class HostMeshTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "BaCd2P2"
        self.relax = self.root / "unitcell" / "relax_2"
        self.relax.mkdir(parents=True)
        (self.relax / "KPOINTS").write_text(grid("1 1 1"))
        self.dos = self.root / "dos"
        self.dos.mkdir()
        (self.dos / "KPOINTS").write_text(grid("2 2 2"))
        self.ibz = self.dos / "IBZKPT"
        self.reduced = ["0 0 0 1", ".5 0 0 3", ".5 .5 0 3", ".5 .5 .5 1"]
        self.path = ["0 0 0 0 ! G", ".25 0 0 0", ".5 0 0 0 ! X"]
        self.band = self.root / "band"
        self.band.mkdir()

    def check(self, stage, directory, sampling, *, error=None, flags=()):
        make_poscar(directory / "POSCAR", ["P"], [1], lattice_a=8)
        (directory / "POTCAR").write_text("TITEL = PAW_PBE P\nZVAL = 5;\nEnd of Dataset\n")
        (directory / "KPOINTS").write_text(sampling)
        tags = "ENCUT=400; ISTART=0; ICHARG=2; PREC=Accurate; LASPH=T; ISMEAR=0; "
        if stage in {"dos", "band"}:
            tags += "EDIFF=1E-6; LHFCALC=T; HFSCREEN=0.2; LORBIT=11; "
            tags += "SIGMA=0.1; NEDOS=10001" if stage == "dos" else "SIGMA=0.01"
        else:
            tags += "EDIFF=1E-8; SIGMA=0.01; LEPSILON=T; IBRION=8; NSW=1"
        (directory / "INCAR").write_text(tags + "\n")
        result = subprocess.run([sys.executable, str(SCRIPTS_DIR / "presubmit_check.py"), str(directory),
                                 "--stage", stage, "--calc-root", str(self.root), *flags],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, int(error is not None), result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["ok"], error is None, report)
        if error:
            self.assertIn(error, " ".join(report["errors"]))
        return report

    def test_dos_doubles_each_axis_of_final_relaxation(self):
        final = self.relax / "continue_2"
        final.mkdir()
        (final / "KPOINTS").write_text(grid("4 3 2"))
        for dimensions in ("1 1 1", "8 4 6", "8 6 3"):
            with self.subTest(dimensions=dimensions):
                self.check("dos", self.dos, grid(dimensions), error="[8, 6, 4]")
        self.check("dos", self.dos, grid("8 6 4"))
        self.check("dos", self.dos, grid("8 6 4", mode="Monkhorst-Pack"), error="[8, 6, 4]")
        (final / "KPOINTS").unlink()
        self.check("dos", self.dos, grid("8 6 4"), error="continue_2")

    def test_invalid_kpoints_returns_actionable_json(self):
        self.check("dos", self.dos, "Mesh\n0\nGamma\n", error="KPOINTS")
        (self.relax / "KPOINTS").write_text("Mesh\n0\nGamma\n")
        self.check("dos", self.dos, grid("2 2 2"), error="relax_2")

    def test_dos_can_infer_an_explicit_full_relaxation_mesh(self):
        (self.relax / "KPOINTS").write_text(explicit(["0 0 0 1", ".5 0 0 1"]))
        self.check("dos", self.dos, grid("4 2 2"))
        (self.relax / "KPOINTS").write_text(explicit(["0 0 0 1", ".5 0 0 3"]))
        self.check("dos", self.dos, grid("4 2 2"), error="Cannot establish")

    def test_band_requires_zero_weight_path_and_weighted_dos_points(self):
        self.ibz.write_text(explicit(self.reduced) + "Tetrahedra\n1 0.01\n1 1 2 3 4\n")
        self.check("band", self.band, grid("1 1 1"), error="zero-weight path")
        for path in ([], ["0 0 0 0"], ["0 0 0 0", "1 0 0 0"]):
            with self.subTest(path=path):
                self.check("band", self.band, explicit(self.reduced + path), error="zero-weight path")
        self.check("band", self.band, explicit(self.path), error="weighted")
        self.check("band", self.band, explicit(self.reduced[:-1] + self.path), error="weights")
        wrong = self.reduced.copy()
        wrong[1] = "0 0 .5 3"
        self.check("band", self.band, explicit(wrong + self.path), error="weights")
        wrong[1] = ".5 0 0 1"
        self.check("band", self.band, explicit(wrong + self.path), error="weights")
        equivalent = ["-.5 0 0 .375", ".5 .5 .5 .125", "0 0 0 .125", ".5 .5 0 .375"]
        result = self.check("band", self.band, explicit(equivalent + self.path))
        self.assertTrue(any("SeeK-path" in warning for warning in result["warnings"]))

    def test_band_accepts_full_grid_with_or_without_ibzkpt(self):
        full = [" ".join([*coords, "1"]) for coords in itertools.product(("0", ".5"), repeat=3)]
        self.check("band", self.band, explicit(full + self.path))
        self.check("band", self.band, explicit(self.reduced + self.path), error="IBZKPT")
        self.ibz.write_text(explicit(self.reduced))
        self.check("band", self.band, explicit(full + self.path))
        self.check("band", self.band, explicit([*full[:-1], full[0], *self.path]), error="weights")

    def test_explicit_dos_mesh_and_ordered_path_reference(self):
        (self.dos / "KPOINTS").write_text(explicit(self.reduced))
        ref = self.root / "sumo-path.kpoints"
        ref.write_text(explicit(self.path))
        flags = ["--band-path-reference", str(ref)]
        self.check("band", self.band, explicit(self.reduced + self.path), flags=flags)
        self.check("band", self.band, explicit(self.reduced + self.path[::-1]), flags=flags, error="order")

    def test_cartesian_band_points_are_compared_in_reciprocal_coordinates(self):
        self.ibz.write_text(explicit(self.reduced))
        # The band POSCAR has 8 Å cubic vectors and scale 1.
        rows = [" ".join([*(str(float(x) / 8) for x in row.split()[:3]), row.split()[3]])
                for row in self.reduced + self.path]
        self.check("band", self.band, explicit(rows, mode="Cartesian"))
        self.check("band", self.band, explicit(rows, mode="Reciprocal"), error="weights")

    def test_dielectric_retains_dos_mesh(self):
        dielectric = self.root / "dielectric"
        dielectric.mkdir()
        self.check("dielectric_pbe", dielectric, grid("1 1 1"), error="DOS mesh")
        self.check("dielectric_pbe", dielectric, grid("2 2 2"))
        ionic = dielectric / "ionic"
        ionic.mkdir()
        self.check("dielectric_ionic", ionic, grid("2 2 2", shift="0.5 0 0"), error="DOS mesh")
        self.check("dielectric_ionic", ionic, grid("2 2 2"))
