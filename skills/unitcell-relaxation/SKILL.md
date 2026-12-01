---
name: unitcell-relaxation
description: "Prepare a standardized primitive cell and run the two successive HSE06 unit-cell relaxations used by DefectSkills."
---

# Unit-cell double relaxation

Start with the confirmed target phase and environment from [Workflow setup](../workflow-setup/SKILL.md). Apply the [shared execution and recovery rules](../workflow-setup/SKILL.md#execution-and-completion).

## Structure and electronic settings

Use `pymatgen` symmetry analysis to generate a symmetry-standardized primitive cell as the starting structure for unit-cell calculations. Use HSE06 (`LHFCALC = True`, `HFSCREEN = 0.2`). Ask the user to specify the exact-exchange mixing parameter (`AEXX`). If none is specified, use the standard HSE06 value of $25\%$ and inform the user that this choice may not reproduce the experimental band gap. Retain the selected mixing parameter for all subsequent hybrid-functional calculations. Use the user-specified plane-wave energy cutoff (`ENCUT`). If none is specified, ask whether to use 400 eV and wait for confirmation. Apply the confirmed cutoff consistently across all calculation stages, including dopants and competing phases, and use the accurate precision setting. Use the PBE PAW datasets recommended by VASP for standard DFT calculations. Record the dataset names and release versions; use the same dataset per element throughout, including elemental references and competing phases. Leave `LREAL` unset. Set `LASPH = True`. Set `LMAXMIX = 4` when $d$ electrons are present and `LMAXMIX = 6` when $f$ electrons are present; otherwise, retain the default value of 2. Perform non-spin-polarized unit-cell calculations.

## Two-stage relaxation and structure check

Use a Γ-centered *k*-point mesh with the smallest positive integers satisfying $N_i a_i > 30\,\text{Å}$, where $a_i$ is the lattice-vector length along the $i$th lattice direction. Equivalently, set $N_i=\lfloor 30\,\text{Å}/a_i\rfloor+1$. Relax atomic positions, cell shape, and volume (`ISIF = 3`) with a force convergence criterion of 0.01 eV/Å, a total-energy convergence criterion of $10^{-6}$ eV (`EDIFF = 1E-6`), and Gaussian smearing (`ISMEAR = 0`) with a width of 0.01 eV (`SIGMA = 0.01`).

Run the first relaxation in `unitcell/relax_1` and the second in `unitcell/relax_2`. Copy the final converged `CONTCAR` from the first relaxation, including its continuation if needed, to `unitcell/relax_2/POSCAR` and retain the same settings.

After `relax_2` converges, compare the relaxed structure with the starting primitive-cell structure. Inspect the lattice parameters, cell volume, and local coordination. If the inspection reveals unexpected structural changes or implausible bond lengths, report the findings and consult the researcher before using the relaxed structure in subsequent calculations.

Pass the final converged CONTCAR and its source path, relaxation inputs, and mesh dimensions to [Unit-cell DOS](../unitcell-dos/SKILL.md). The final relaxed cell is also the structural reference for [Hybrid band structure](../unitcell-band-structure/SKILL.md), [Dielectric constant](../unitcell-dielectric/SKILL.md), and [Defect calculations](../defect-calculations/SKILL.md).

## References

- [Krukau et al. (2006), HSE06](https://doi.org/10.1063/1.2404663)
- [Perdew et al. (1996), PBE](https://doi.org/10.1103/PhysRevLett.77.3865)
