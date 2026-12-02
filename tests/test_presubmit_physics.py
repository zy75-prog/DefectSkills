"""Regression tests for phase relaxation and defect electron counts."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_helpers import SCRIPTS_DIR, make_poscar


class PresubmitPhysicsTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)

    def write_inputs(self, relative_path, tags, *, zval=6):
        calc = self.root / relative_path
        calc.mkdir(parents=True, exist_ok=True)
        (calc / "POSCAR").write_text("O2\n1\n20 0 0\n0 20 0\n0 0 20\nO\n2\nDirect\n"
                                    "0.47 0.5 0.5\n0.53 0.5 0.5\n")
        (calc / "KPOINTS").write_text("Gamma\n0\nGamma\n1 1 1\n0 0 0\n")
        valence = f"ZVAL = {zval};\n" if zval is not None else ""
        (calc / "POTCAR").write_text(f"TITEL = PAW_PBE O\n{valence}End of Dataset\n")
        (calc / "INCAR").write_text(
            "ISTART=0; ICHARG=2; ENCUT=400; PREC=Accurate; LASPH=T\n"
            "IBRION=2; NSW=200; EDIFFG=-0.01; ISMEAR=0; LWAVE=F; LCHARG=F\n"
            "LHFCALC=T; HFSCREEN=0.2\n" + tags + "\n"
        )
        return calc

    def check(self, calc, stage, *options, expected_errors=()):
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "presubmit_check.py"), str(calc),
             "--stage", stage, "--calc-root", str(self.root), *options],
            text=True, capture_output=True,
        )
        self.assertEqual(proc.returncode, int(bool(expected_errors)), proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["ok"], not expected_errors)
        for message in expected_errors:
            self.assertIn(message, "\n".join(report["errors"]))

    def test_phase_isif_in_both_relaxations(self):
        for relaxation in ("relax_1", "relax_2"):
            for molecular in (False, True):
                flags = ["--molecular-reference"] if molecular else []
                required = 2 if molecular else 3
                for isif in (2, 3, 2.5, "Inf", None):
                    with self.subTest(relaxation=relaxation, molecular=molecular, isif=isif):
                        tags = "EDIFF=1e-6; SIGMA=0.01"
                        if molecular:
                            tags += "; ISPIN=2; NUPDOWN=2"
                        if isif is not None:
                            tags += f"; ISIF={isif}"
                        calc = self.write_inputs(f"phase_diagram/mp-123_O2/{relaxation}", tags)
                        self.check(calc, "phase_diagram_relax", *flags,
                                   expected_errors=() if isif == required else ("ISIF",))

    def test_molecular_reference_requires_elemental_composition_and_cubic_cell(self):
        calc = self.write_inputs("phase_diagram/mp-123_O2/relax_1",
                                 "EDIFF=1e-6; SIGMA=0.01; ISIF=2; ISPIN=2; NUPDOWN=2")
        make_poscar(calc / "POSCAR", ["O"], [2], lattice_a=10)
        self.check(calc, "phase_diagram_relax", "--molecular-reference", expected_errors=("20 Å cubic",))
        make_poscar(calc / "POSCAR", ["O"], [2], lattice_a=20)
        poscar = calc / "POSCAR"
        lines = poscar.read_text().splitlines()
        lines[3] = "12 16 0"  # Correct lengths with a non-orthogonal lattice.
        poscar.write_text("\n".join(lines) + "\n")
        self.check(calc, "phase_diagram_relax", "--molecular-reference", expected_errors=("20 Å cubic",))
        lines[2] = "16 -12 0"  # Rotated orthogonal 20 Å cube.
        poscar.write_text("\n".join(lines) + "\n")
        self.check(calc, "phase_diagram_relax", "--molecular-reference")
        make_poscar(calc / "POSCAR", ["O", "H"], [1, 1], lattice_a=20)
        with (calc / "POTCAR").open("a") as stream:
            stream.write("TITEL = PAW_PBE H\nZVAL = 1;\nEnd of Dataset\n")
        self.check(calc, "phase_diagram_relax", "--molecular-reference", expected_errors=("one element",))

    def test_molecular_reference_requires_gamma_only(self):
        calc = self.write_inputs("phase_diagram/mp-123_O2/relax_2",
                                 "EDIFF=1e-6; SIGMA=0.01; ISIF=2; ISPIN=2; NUPDOWN=2")
        for sampling, errors in (
            ("0\nGamma\n2 2 2\n", ("Gamma-only",)),
            ("0\nGamma\n1 1 1\n0.5 0 0\n", ("Gamma-only",)),
            ("1\nReciprocal\n0 0 0 1\n", ()),
            ("1\nReciprocal\n0 0 0.4 1\n", ("Gamma-only",)),
        ):
            with self.subTest(sampling=sampling):
                (calc / "KPOINTS").write_text("Mesh\n" + sampling)
                self.check(calc, "phase_diagram_relax", "--molecular-reference", expected_errors=errors)
        (calc / "KPOINTS").write_text("\n1\nReciprocal\n0 0 0 1D+00\n")
        self.check(calc, "phase_diagram_relax", "--molecular-reference")

    def test_molecular_oxygen_triplet(self):
        cases = [
            ("", ("ISPIN",)), ("ISPIN=1; NUPDOWN=2", ("ISPIN",)),
            ("ISPIN=2; NUPDOWN=0; MAGMOM=2*1", ("NUPDOWN",)),
            ("ISPIN=2; NUPDOWN=2", ()), ("ISPIN=2", ()),
            ("ISPIN=2; MAGMOM=2*-1.2; NUPDOWN=-1", ()),
            ("ISPIN=2; MAGMOM=1 -1", ("MAGMOM",)),
            ("ISPIN=2; MAGMOM=nonsense", ("MAGMOM",)),
        ]
        for settings, errors in cases:
            with self.subTest(settings=settings):
                calc = self.write_inputs("phase_diagram/O2/relax_2",
                                         "EDIFF=1e-6; SIGMA=0.01; ISIF=2; " + settings)
                self.check(calc, "phase_diagram_relax", "--molecular-reference", expected_errors=errors)

    def test_molecular_oxygen_rule_does_not_apply_to_nitrogen(self):
        calc = self.write_inputs("phase_diagram/N2/relax_1", "EDIFF=1e-6; SIGMA=0.01; ISIF=2; ISPIN=1")
        (calc / "POSCAR").write_text((calc / "POSCAR").read_text().replace("\nO\n", "\nN\n"))
        (calc / "POTCAR").write_text("TITEL = PAW_PBE N\nZVAL = 5;\nEnd of Dataset\n")
        self.check(calc, "phase_diagram_relax", "--molecular-reference")

    def optical_inputs(self, tags):
        calc = self.write_inputs("dielectric/electronic", "")
        (calc / "INCAR").write_text(
            "ISTART=0; ICHARG=2; ENCUT=400; PREC=Accurate; LASPH=T; LHFCALC=T; HFSCREEN=0.2\n"
            "EDIFF=1e-8; ISMEAR=0; SIGMA=0.01; LOPTICS=T\n" + tags + "\n"
        )
        dos = self.root / "dos"
        dos.mkdir(exist_ok=True)
        (dos / "KPOINTS").write_bytes((calc / "KPOINTS").read_bytes())
        return calc, dos

    def test_optical_uses_effective_dos_band_count(self):
        calc, dos = self.optical_inputs("NBANDS=48; NEDOS=4000")
        (dos / "INCAR").write_text("NBANDS = 20\n")
        (dos / "OUTCAR").write_text(" number of bands    NBANDS= 24\n")
        self.check(calc, "dielectric_electronic")
        self.check(calc, "dielectric_electronic", "--dos-nbands", "20", expected_errors=("NBANDS",))
        (calc / "INCAR").write_text((calc / "INCAR").read_text().replace("NBANDS=48", "NBANDS=40"))
        self.check(calc, "dielectric_electronic", expected_errors=("NBANDS",))

    def test_optical_reads_vasprun_parameters_not_incar(self):
        calc, dos = self.optical_inputs("NBANDS=48; NEDOS=4000")
        (dos / "vasprun.xml").write_text(
            '<modeling><incar><i name="NBANDS">20</i></incar>'
            '<parameters><separator name="electronic"><i type="int" name="NBANDS">24</i>'
            '</separator></parameters></modeling>'
        )
        self.check(calc, "dielectric_electronic")
        (dos / "OUTCAR").write_text(" number of bands    NBANDS= 25\n")
        self.check(calc, "dielectric_electronic", expected_errors=("NBANDS",))

    def test_optical_reference_unavailable_and_input_only_reference(self):
        calc, dos = self.optical_inputs("NBANDS=48; NEDOS=4000")
        (dos / "INCAR").write_text("NBANDS = 24\n")
        self.check(calc, "dielectric_electronic", expected_errors=("NBANDS",))
        self.check(calc, "dielectric_electronic", "--dos-nbands", "24")
        (dos / "OUTCAR").write_text("No effective band count here.\n")
        self.check(calc, "dielectric_electronic", "--dos-nbands", "24", expected_errors=("NBANDS",))

    def test_optical_requires_both_tags_and_allows_confirmed_frequency_grid(self):
        for tags, options, errors in (
            ("", (), ("NEDOS", "NBANDS")),
            ("NBANDS=48", (), ("NEDOS",)), ("NEDOS=4000", (), ("NBANDS",)),
            ("NEDOS=10001; NBANDS=48", (), ("NEDOS",)),
            ("NEDOS=6000; NBANDS=48", ("--optical-nedos", "6000"), ()),
            ("NEDOS=1; NBANDS=48", ("--optical-nedos", "1"), ("NEDOS",)),
        ):
            with self.subTest(tags=tags, options=options):
                calc, dos = self.optical_inputs(tags)
                (dos / "OUTCAR").write_text(" number of bands    NBANDS= 24\n")
                self.check(calc, "dielectric_electronic", *options, expected_errors=errors)

    def defect_inputs(self, folder, nelect, zval=6):
        tags = ("ISIF=2; EDIFF=1e-5; SIGMA=0.05; LREAL=Auto; PRECFOCK=Fast\n"
                "ISPIN=2; ISYM=0; MAGMOM=2*0.6")
        if nelect is not None:
            tags += f"; NELECT={nelect}"
        return self.write_inputs(f"defect/relaxation/{folder}", tags, zval=zval)

    def test_missing_valence_or_electron_count(self):
        for zval, nelect, messages in (
            (6, 11, ()), (6, None, ("NELECT",)), (None, 11, ("ZVAL",)),
            (None, None, ("ZVAL", "NELECT")), (6, 13, ("NELECT",)),
        ):
            with self.subTest(zval=zval, nelect=nelect):
                calc = self.defect_inputs("vac_1_O/charge_1", nelect, zval)
                self.check(calc, "defect_relax", expected_errors=messages)

    def test_neutral_and_negative_charge(self):
        for folder, nelect in (("bulk", None), ("vac_1_O/charge_0", 12),
                               ("vac_1_O/charge_-1/continue_2", 13)):
            with self.subTest(folder=folder):
                self.check(self.defect_inputs(folder, nelect), "defect_relax")

    def test_explicit_charge_must_agree_with_path(self):
        for folder in ("bulk", "vac_1_O/charge_-1/continue_2"):
            with self.subTest(folder=folder):
                calc = self.defect_inputs(folder, 11)
                self.check(calc, "defect_relax", "--charge", "1", expected_errors=("--charge",))

    def test_molecular_reference_invalid_for_defect_relaxation(self):
        calc = self.defect_inputs("bulk", None)
        self.check(calc, "defect_relax", "--molecular-reference", expected_errors=("--molecular-reference",))
