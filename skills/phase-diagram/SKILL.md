---
name: phase-diagram
description: "Select competing Materials Project phases, relax them, and determine chemical-potential stability vertices for DefectSkills."
---

# Phase diagram and chemical potentials

Use the agreed target-phase, hybrid-functional, cutoff, and PAW settings established by [Workflow setup](../workflow-setup/SKILL.md) and [Double relaxation](../unitcell-relaxation/SKILL.md). Apply the [shared execution and recovery rules](../workflow-setup/SKILL.md#execution-and-completion).

## Candidate phases

Ask the user to confirm the suggested cutoff of 0.05 eV/atom for the Materials Project energy above the convex hull ($E_{\mathrm{hull}}$) or to specify another cutoff. Query the Materials Project using `mp-api` to identify candidate phases covering the host chemical system, all subsystems, and elemental references. Include phases with Materials Project $E_{\mathrm{hull}}$ at or below the selected cutoff, and always include the target material. Retain all structurally distinct phases. Among structurally equivalent entries, retain the entry with the lowest Materials Project $E_{\mathrm{hull}}$. Under `phase_diagram`, name each candidate folder `mp-<ID>_<formula>` (e.g., `mp-8279_BaCd2P2`), using its Materials Project ID followed by its chemical formula.

## Phase calculations

For each crystalline phase, including the target material, write `relax_1/POSCAR` using the lattice vectors and atomic positions returned for the selected Materials Project ID. Use `ISIF = 3` in both `relax_1` and `relax_2`. Retain the unit-cell structural-relaxation `INCAR` settings prescribed in [Unit-cell double relaxation](../unitcell-relaxation/SKILL.md) and generate *k*-point sampling with `pymatgen`, using the Materials Project prescription of `reciprocal_density = 64`. Perform non-spin-polarized calculations for nonmagnetic elemental and competing-phase references.

For molecular elemental references, use the correct ground-state spin multiplicity (for example, a spin-polarized triplet for O₂), center the molecule in a fixed $20\times20\times20$ Å cubic cell, and use Γ-only sampling. Relax only the molecular atomic positions (`ISIF = 2`) in both `relax_1` and `relax_2`. Retain the same hybrid-functional and numerical settings across all phases apart from these molecular exceptions.

For each candidate, including the target material, run `relax_1` and `relax_2` as siblings in the candidate's directory under `phase_diagram`. Start the second relaxation from the final converged structure of the first. Extract the phase energy only from the converged `relax_2` or its converged continuation under `phase_diagram`, and record the source path. Exclude and report candidates without a completed second relaxation.

## Stability region and chemical potentials

Calculate formation energies in eV per formula unit from these total energies and select the lowest-energy structure at each composition. Supply `pymatgen` with the composition and total energy of each selected cell. It normalizes the energies per atom when constructing the convex hull. Use the hull to determine the target material's chemical-potential stability region. If no stability region exists, ask the researcher how to proceed before performing vertex-dependent analysis. Report boundary constraints and endpoint values, elemental reference energies $\mu_X^0$, and, for each vertex, the coexisting phases and the absolute ($\mu_X$) and relative ($\Delta\mu_X = \mu_X - \mu_X^0$) chemical potentials. Express the reference energies and chemical potentials in eV per atom. For dopants, ask the user to select reservoir conditions and determine the chemical potentials constrained by relevant dopant-containing phases.

Pass the calculated elemental reference energies, stability-region vertices, and absolute chemical potentials to [Postprocessing and defect formation energies](../postprocessing/SKILL.md) and [Defect thermodynamics](../defect-thermodynamics/SKILL.md).

## References

- [Jain et al. (2013), Materials Project](https://doi.org/10.1063/1.4812323)
- [Chen et al. (2013), chemical-potential stability regions](https://doi.org/10.1002/adma.201203146)
