---
name: postprocessing
description: "Validate DefectSkills static calculations and host references, apply charged-defect corrections, and compute formation-energy diagrams."
---

# Postprocessing and defect formation energies

Use the completed static hierarchy from [Defect calculations](../defect-calculations/SKILL.md), the [unit-cell DOS](../unitcell-dos/SKILL.md), the band edges and gap accepted after the [band-structure comparison](../unitcell-band-structure/SKILL.md), and the [dielectric tensors](../unitcell-dielectric/SKILL.md). Use the [phase-diagram](../phase-diagram/SKILL.md) energies in the audit and the stability vertices for evaluating reservoir conditions.

## Validation before postprocessing

Before extracting formation energies, audit the completed calculations against the prompts and confirmed user choices:

- **Inputs and consistency:** Read back the inputs and effective settings recorded in the outputs. Verify composition, species ordering, pseudopotential datasets, charge states and `NELECT`, functional and mixing parameter, cutoff energy, *k*-point mesh, spin polarization treatment, and stage-specific numerical settings. Check that defect and defect-free supercell static calculations use matching settings, apart from differences required by composition and charge.
- **Structures and convergence:** Trace each static POSCAR to the final converged relaxation CONTCAR, including any continuation directories. Verify atom counts, lattice vectors, and geometry. Check electronic convergence and normal termination of each static calculation, and electronic and ionic convergence, the prescribed force convergence criterion, and normal termination of its source relaxation. Confirm that static calculations keep the intended relaxed structure fixed.
- **Copied files and provenance:** Verify the source-to-destination mapping and checksums of copied files. Ensure that INCAR, POSCAR, KPOINTS, POTCAR, OUTCAR, and vasprun.xml belong to the same calculation and charge state; exclude stale, incomplete, or mixed outputs. Confirm that the static calculation hierarchy contains every intended completed calculation and the correct defect-free reference.
- **Analysis references:** Verify that the dielectric tensors, band edges, DOS, electron count, cell volume, site multiplicities, and phase-diagram energies come from the intended calculations and use consistent structures, coordinate frames, energy references, and cell normalization where required.

Report discrepancies and validation outcomes. Resolve failures before postprocessing the affected calculations; do not silently substitute missing results or settings.

## Extract energies and apply corrections

If provided, use `defect_postprocessing.py` as a reference for postprocessing with `pydefect`, following [Optional supporting files](../workflow-setup/SKILL.md#optional-supporting-files). For each validated static calculation, use `pymatgen` to extract the final energy from vasprun.xml and verify that it agrees with the final `energy(sigma->0)` value in OUTCAR.

Use the electronic and ionic dielectric tensors from [Dielectric constant](../unitcell-dielectric/SKILL.md) directly when the primitive and conventional cells share the same Cartesian orientation; otherwise, apply the Cartesian rotation recorded for the primitive-to-conventional mapping. Apply the prescribed Kumagai–Oba charged-defect finite-size corrections in `pydefect` using the electronic and ionic dielectric tensors, each expressed in the defect-supercell Cartesian frame, together with atomic-site potentials from the defect and defect-free supercells. When the Kumagai–Oba correction is used, verify that the reported total correction equals the sum of the point-charge and potential-alignment-like terms from `pydefect`. Do not apply FNV unless requested by the user, and never combine the FNV and Kumagai–Oba corrections for the same formation energy. Inspect the potential alignment and flag unreliable corrections, missing data, and unconverged calculations.

If the unit-cell electronic-structure calculations locate the VBM away from Γ, verify that it folds onto supercell Γ. If it does not, report the mismatch and seek user guidance before proceeding. Extract the defect-free supercell VBM from its eigenvalues and occupations. Generate the two required `pydefect` inputs for the current study, using any supplied YAML files only as templates. In `unitcell.yaml`, record the system name, set `vbm` to the defect-free supercell VBM, and set `cbm` to that VBM plus the unit-cell fundamental band gap. Store the full electronic and ionic dielectric tensors, including off-diagonal components, in `ele_dielectric_const` and `ion_dielectric_const`, respectively. In `standard_energies.yaml`, set the reference energies to zero for every relevant element, including dopants.

## Formation energies

Calculate the formation energy of defect $D$ in charge state $q$ as

$$
\begin{aligned}
E_f(D,q;\{\mu_i\},E_F)
={}& E_{\mathrm{tot}}(D,q)-E_{\mathrm{tot}}(\mathrm{host})
-\sum_i n_i\mu_i \\
&+q(E_{\mathrm{VBM}}+E_F)+E_{\mathrm{corr}}(D,q),
\end{aligned}
$$

where $E_{\mathrm{tot}}(D,q)$ and $E_{\mathrm{tot}}(\mathrm{host})$ are the static total energies of the defect and defect-free supercells, respectively; $n_i$ is positive for atoms added and negative for atoms removed; $\mu_i$ is the absolute elemental chemical potential; $E_{\mathrm{VBM}}$ is the VBM energy of the defect-free supercell; $E_F$ is referenced to the VBM; and $E_{\mathrm{corr}}$ is the finite-size correction, including its potential-alignment term.

First evaluate the formation-energy equation at $E_F=0$ with all chemical potentials set to zero. The absolute chemical potentials from [Phase diagram and chemical potentials](../phase-diagram/SKILL.md) can then be applied as

$$
\begin{aligned}
&E_f(D,q;\{\mu_i\},E_F=0) \\
&\quad = E_f(D,q;\{\mu_i=0\},E_F=0) - \sum_i n_i\mu_i.
\end{aligned}
$$

Export a JSON file with the defect-free supercell VBM, the unit-cell fundamental gap, and each defect's name and charge-state list. For each defect and charge state, report the lowest formation energy across configurations at the VBM with all chemical potentials set to zero. List these energies in eV in the same order as the charge states. Include the corresponding composition changes, source paths, and correction terms for subsequent evaluation at each chemical-potential vertex. Preserve all configurations in the calculation record.

At each vertex from [Phase diagram and chemical potentials](../phase-diagram/SKILL.md), plot the formation energies after applying that vertex's absolute chemical potentials. Plot over $0\leq E_F\leq E_g$, with the VBM at zero and $E_g$ the unit-cell fundamental gap. Show only each defect's lowest-energy charge-state envelope.

## Handoff

After postprocessing, ask the user whether to apply the companion guide [Scientific validation and follow-up](../scientific-validation/SKILL.md) to assess whether the results of the defect calculations are reliable. It covers electrostatic corrections, charge-state completeness, charge-transition levels, and metastable configurations, and identifies cases that warrant follow-up calculations. The guide is available in the [DefectSkills GitHub repository](../../README.md#scientific-validation-and-follow-up).

Provide the formation-energy JSON and the vertex-specific energies at the VBM to [Defect thermodynamics](../defect-thermodynamics/SKILL.md).

## References

- [Kumagai et al. (2021), pydefect](https://doi.org/10.1103/PhysRevMaterials.5.123803)
- [Kumagai and Oba (2014), finite-size correction](https://doi.org/10.1103/PhysRevB.89.195205)
- [Freysoldt et al. (2014), point-defect formation energies](https://doi.org/10.1103/RevModPhys.86.253)
