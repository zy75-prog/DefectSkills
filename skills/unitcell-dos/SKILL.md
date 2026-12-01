---
name: unitcell-dos
description: "Calculate the dense-grid hybrid density of states and extract unit-cell band edges and the fundamental gap for DefectSkills."
---

# Unit-cell density of states

Use the final relaxed primitive cell, relaxation `INCAR`, and mesh dimensions from [Double relaxation](../unitcell-relaxation/SKILL.md). Apply the [shared execution and recovery rules](../workflow-setup/SKILL.md#execution-and-completion).

Calculate the DOS in `dos` using the final relaxed unit cell and target hybrid functional. Start from the unit-cell `INCAR` and remove `IBRION`, `NSW`, `EDIFFG`, and `ISIF` settings. Use Gaussian smearing with `SIGMA = 0.1` eV unless the user specifies another width. Double each dimension of the relaxation *k*-point mesh, $(2N_1\times2N_2\times2N_3)$, and set `NEDOS = 10001` for the DOS energy grid. Use `pymatgen` to extract the valence-band maximum (VBM), conduction-band minimum (CBM), and fundamental gap directly from the dense-grid eigenvalues and occupations. Preserve these results, the DOS, electron count, and cell volume.

Set `LORBIT = 11` to retain orbital projections.

Pass the DOS inputs and weighted mesh to [Hybrid band structure](../unitcell-band-structure/SKILL.md) and [Dielectric constant](../unitcell-dielectric/SKILL.md). Supply the DOS, electron count, primitive-cell volume, and confirmed band-edge results to [Postprocessing and defect formation energies](../postprocessing/SKILL.md) and [Defect thermodynamics](../defect-thermodynamics/SKILL.md) as required.
