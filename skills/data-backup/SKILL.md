---
name: data-backup
description: "Archive the DefectSkills calculation hierarchy, selected inputs and outputs, defect metadata, and POTCAR specifications."
---

# DefectSkills data backup

Use the calculation root and verified calculation hierarchy from the study.

Create a `backup` folder under the specified absolute calculation root directory. Preserve the calculation folder hierarchy within it and back up only the following files, excluding POTCAR files:

- **Relaxation calculations:** VASP inputs, retaining only the final CONTCAR, OUTCAR, and vasprun.xml among the VASP outputs.
- **Static calculations:** VASP inputs, retaining only OUTCAR and vasprun.xml among the VASP outputs.
- **Dielectric constant calculations:** VASP inputs, retaining only OUTCAR and vasprun.xml among the VASP outputs; do not back up CONTCAR.
- **Defect metadata:** `defect_metadata.json`, retaining its relative path.
- **Pseudopotential specifications.** Put `POTCAR.specs` directly inside `backup`. For each element, list the selected potential identifier and the `TITEL`, `ZVAL`, and `ENMAX` metadata recorded in `OUTCAR`. State that POTCAR reconstruction must follow the species order in the corresponding `POSCAR`. Do not include any POTCAR content in this file.

Verify that all specified files have been copied correctly by comparing checksums. Do not remove or modify the original VASP calculations during backup.
