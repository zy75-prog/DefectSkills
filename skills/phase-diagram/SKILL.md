---
name: phase-diagram
description: "Select competing Materials Project phases, relax them, and determine chemical-potential stability vertices for DefectSkills."
---

# Phase diagram and chemical potentials

Use the agreed target-phase, hybrid-functional, cutoff, and PAW settings established by [Workflow setup](../workflow-setup/SKILL.md) and [Double relaxation](../unitcell-relaxation/SKILL.md). Apply the [shared execution and recovery rules](../workflow-setup/SKILL.md#execution-and-completion).

## Candidate phases

Ask the user to confirm the suggested Materials Project $E_{\mathrm{hull}}$ cutoff of 0.05 eV/atom or to specify another cutoff. Query the Materials Project using `mp-api` to identify candidate phases covering the host chemical system, all subsystems, and elemental references. Include phases with Materials Project $E_{\mathrm{hull}}$ at or below the selected cutoff, and always include the target material. Retain all structurally distinct phases. Among structurally equivalent entries, retain the entry with the lowest Materials Project $E_{\mathrm{hull}}$. Under `phase_diagram`, name each candidate folder `mp-<ID>_<formula>` (e.g., `mp-8279_BaCd2P2`), using its Materials Project ID followed by its chemical formula.

## Phase calculations

Generate the *k*-point sampling using `pymatgen` with `reciprocal_density = 64`, following the Materials Project prescription. Retain the unit-cell structural-relaxation INCAR settings prescribed in [Double relaxation](../unitcell-relaxation/SKILL.md). Perform non-spin-polarized calculations for nonmagnetic elemental and competing-phase references. For molecular elemental references, use the ground-state spin multiplicity of the molecule. For example, the O₂ molecule requires a spin-polarized triplet calculation. Place each molecule at the center of a fixed $20\times20\times20$ Å cubic cell and use Γ-only *k*-point sampling. Relax only atomic positions, keeping the cell fixed (`ISIF = 2`). Use the same hybrid-functional and numerical settings across all phases, except for the molecular sampling, spin, and fixed-cell settings specified above.

Run `relax_1` and `relax_2` as sibling directories within each phase's `phase_diagram/mp-<ID>_<formula>` directory. Start `relax_2` from the final converged structure of `relax_1`, using the converged continuation if there is one. Apply the same directory structure to the target material. For phase-stability and chemical-potential analysis, use only the target material's separately calculated `phase_diagram` results.

## Stability region and chemical potentials

For every candidate structure, including the host, extract the total energy only from its final converged `relax_2` or continuation under `phase_diagram`. Do not use `relax_1`, interrupted runs, or superseded continuations. Record the selected source path. Exclude and report candidates without a completed second relaxation. Calculate formation energies in eV per formula unit from these total energies and select the lowest-energy structure at each composition. Use `pymatgen` to construct the convex-hull phase diagram from energies normalized per atom and determine the chemical-potential stability region of the target material, including its boundaries and vertices. If no stability region exists, report this and ask the researcher how to proceed before performing vertex-dependent analysis. Report the absolute chemical potentials $\mu_X$, elemental reference energies $\mu_X^0$, and relative chemical potentials $\Delta\mu_X = \mu_X - \mu_X^0$, all in eV per atom. Use the absolute chemical potentials in defect formation energies. Report the boundary constraints and endpoint values. For each vertex, report the chemical potentials and coexisting phases. For dopants, ask the user to select reservoir conditions and determine chemical potentials constrained by relevant dopant-containing phases; host vertices alone do not determine them.

Pass the calculated elemental reference energies, stability-region vertices, and absolute chemical potentials to [Postprocessing and defect formation energies](../postprocessing/SKILL.md) and [Defect thermodynamics](../defect-thermodynamics/SKILL.md).

## References

- [Jain et al. (2013), Materials Project](https://doi.org/10.1063/1.4812323)
- [Chen et al. (2013), chemical-potential stability regions](https://doi.org/10.1002/adma.201203146)
