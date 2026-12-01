---
name: unitcell-relaxation
description: "Prepare a standardized primitive cell and run the two successive hybrid-functional unit-cell relaxations used by DefectSkills."
---

# Unit-cell double relaxation

Start with the confirmed target phase and environment from [Workflow setup](../workflow-setup/SKILL.md). Apply the [shared execution and recovery rules](../workflow-setup/SKILL.md#execution-and-completion).

## Structure and electronic settings

Use `pymatgen` symmetry analysis to generate a symmetry-standardized primitive cell as the starting structure for unit-cell calculations. Use the HSE06 screened hybrid functional by default (`LHFCALC = True`, `HFSCREEN = 0.2`). Ask the user to specify the exact-exchange mixing parameter (`AEXX`). If none is specified, use the standard HSE06 value of $25\%$ and inform the user that this choice may not reproduce the experimental band gap. Retain the selected mixing parameter for all subsequent hybrid-functional calculations. Use the user-specified plane-wave energy cutoff (`ENCUT`). If none is specified, ask whether to use 400 eV and wait for confirmation. Apply the confirmed cutoff consistently across all calculation stages, including dopants and competing phases, and set `PREC = Accurate`. Use the PBE PAW datasets recommended by VASP for standard DFT calculations. Record the dataset names and release versions; use the same dataset per element throughout, including elemental references and competing phases. Leave `LREAL` unset. Set `LASPH = True`. If $f$ electrons are present, use `LMAXMIX = 6`. Otherwise, use `LMAXMIX = 4` if $d$ electrons are present and retain the default value of 2 in all other cases. Perform non-spin-polarized unit-cell calculations.

## Two-stage relaxation and structure check

Use a Γ-centered *k*-point mesh with the smallest positive integers satisfying $N_i a_i > 30\,\text{Å}$, where $a_i$ is the lattice-vector length along the $i$th lattice direction. Equivalently, set $N_i=\lfloor 30\,\text{Å}/a_i\rfloor+1$. Relax atomic positions, cell shape, and volume (`ISIF = 3`) using the [general relaxation settings](../workflow-setup/SKILL.md#execution-and-completion), a total-energy convergence criterion of $10^{-6}$ eV (`EDIFF = 1E-6`), and Gaussian smearing (`ISMEAR = 0`) with a width of 0.01 eV (`SIGMA = 0.01`). Run the two successive relaxations in `unitcell/relax_1` and `unitcell/relax_2`, using the `CONTCAR` from the converged first relaxation (including its final continuation, if needed) as the `POSCAR` in `relax_2`. Retain the `relax_1` settings.

After `relax_2` converges, compare the relaxed structure with the starting primitive-cell structure. Inspect the lattice parameters, cell volume, and local coordination. If the inspection reveals unexpected structural changes or implausible bond lengths, report the findings and consult the researcher before using the relaxed structure in subsequent calculations.

Pass the final converged `CONTCAR` and its source path, relaxation inputs, and mesh dimensions to [Unit-cell DOS](../unitcell-dos/SKILL.md). The final relaxed cell is also the structural reference for [Hybrid band structure](../unitcell-band-structure/SKILL.md), [Dielectric constant](../unitcell-dielectric/SKILL.md), and [Defect calculations](../defect-calculations/SKILL.md).

## References

- [Krukau et al. (2006), HSE06](https://doi.org/10.1063/1.2404663)
- [Perdew et al. (1996), PBE](https://doi.org/10.1103/PhysRevLett.77.3865)
