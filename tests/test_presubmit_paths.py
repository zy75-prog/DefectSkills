"""Stage directory regressions from the input and hierarchy review."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from presubmit_check import check_path_hierarchy


class PresubmitPathTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "BaCd2P2"

    def test_accepted_paths(self):
        cases = {
            "unitcell_relax": ["unitcell/relax_1", "unitcell/relax_2/continue_12"],
            "dos": ["dos"],
            "band": ["band"],
            "dielectric_pbe": ["dielectric"],
            "dielectric_ionic": ["dielectric/ionic"],
            "dielectric_electronic": ["dielectric/electronic"],
            "phase_diagram_relax": [
                "phase_diagram/mp-8279_BaCd2P2/relax_2/continue_1",
                "phase_diagram/O2/relax_1",
            ],
            "defect_pbe_screen": [
                "defect/relaxation/inter_Cd/PBE_screening/random_12/charge_0/continue_2",
            ],
            "defect_relax": [
                "defect/relaxation/bulk/continue_1",
                "defect/relaxation/vac_1_Cd/charge_-2",
                "defect/relaxation/as_12_P_on_Cd/charge_1",
                "defect/relaxation/Na_1_Cd/charge_-1/continue_2",
                "defect/relaxation/inter_Cd/hybrid_relaxation/site_2/charge_0",
            ],
            "defect_static": [
                "defect/static/bulk",
                "defect/static/vac_1_Cd/charge_0",
                "defect/static/inter_Cd/hybrid_relaxation/random_2/charge_-1",
            ],
        }
        for stage, paths in cases.items():
            for path in paths:
                for root in (self.root, None):
                    with self.subTest(stage=stage, path=path, root=root):
                        self.assertEqual(check_path_hierarchy(self.root / path, root, stage), [])

    def test_misplaced_jobs_and_noncanonical_names(self):
        cases = {
            "unitcell_relax": ["unitcell/relax_2/continue_1/continue_2"],
            "dos": ["dos/continue_1", "backup/dos"],
            "band": ["band/continue_1"],
            "dielectric_pbe": ["elsewhere", "dielectric/ionic"],
            "dielectric_ionic": ["dielectric", "dielectric/ionic/continue_1"],
            "dielectric_electronic": ["dielectric/ionic"],
            "phase_diagram_relax": [
                "phase_diagram/subsystem/mp-56_Ba/relax_1",
                "phase_diagram/mp-8279_Ba_CdP_2/relax_1",
                "phase_diagram/mp-56_Ba/continue_1",
            ],
            "defect_pbe_screen": ["defect/relaxation/inter_P/hybrid_relaxation/site_1/charge_0"],
            "defect_relax": [
                "continue_1",
                "defect/relaxation/vac_001_Ba/charge_0",
                "defect/relaxation/vac_1_Ba/charge_+1",
                "defect/relaxation/vac_1_Ba/charge_0_continue_1",
                "defect/relaxation/inter_Cd/charge_0",
                "defect/relaxation/inter_Cd/hybrid_relaxation/site_001/charge_0",
                "defect/relaxation/inter_Cd/PBE_screening/random_1/charge_0",
            ],
            "defect_static": [
                "defect/relaxation/vac_1_Cd/charge_0",
                "defect/static/vac_1_Cd/charge_0/continue_1",
                "defect/static/inter_Cd/random_1/charge_0",
                "defect/static/inter_Cd/PBE_screening/random_1/charge_0",
            ],
        }
        for stage, paths in cases.items():
            for path in paths:
                for root in (self.root, None):
                    with self.subTest(stage=stage, path=path, root=root):
                        self.assertTrue(check_path_hierarchy(self.root / path, root, stage))

    def test_explicit_root_checks_containment(self):
        self.assertTrue(check_path_hierarchy(self.root.parent / "other" / "dos", self.root, "dos"))
        self.assertTrue(check_path_hierarchy(self.root, self.root, "dos"))

    def test_ambiguous_or_custom_root_can_be_supplied(self):
        custom = self.root.parent / "custom-campaign"
        self.assertTrue(check_path_hierarchy(custom / "dos", None, "dos"))
        self.assertEqual(check_path_hierarchy(custom / "dos", custom, "dos"), [])
        archived = self.root / "backup" / "BaCd2P2" / "dos"
        self.assertTrue(check_path_hierarchy(archived, None, "dos"))
        self.assertTrue(check_path_hierarchy(archived, self.root, "dos"))
