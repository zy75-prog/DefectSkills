---
name: unitcell-dielectric
description: "Calculate the primitive-cell electronic and ionic dielectric tensors for DefectSkills charged-defect corrections."
---

# Dielectric constant

Use the final relaxed cell from [Double relaxation](../unitcell-relaxation/SKILL.md) and the inputs and mesh from [Unit-cell DOS](../unitcell-dos/SKILL.md). Apply the [shared execution and recovery rules](../workflow-setup/SKILL.md#execution-and-completion).

Use the final relaxed primitive-cell structure and the DOS inputs, with the changes specified below. Remove the inherited `NEDOS` setting, set `SIGMA = 0.01` eV, and retain the DOS *k*-point mesh for both electronic and ionic contributions. For GGA-PBE calculations, remove `LHFCALC`, `HFSCREEN`, `AEXX`, `PRECFOCK`, and any other hybrid-DFT settings. Leave `LREAL` unset, remove the force convergence criterion, and tighten the total-energy convergence criterion to $10^{-8}$ eV.

Ask the user whether to use GGA-PBE (default) or the target hybrid functional for the electronic contribution. In either case, obtain the ionic tensor from a GGA-PBE density-functional perturbation theory response calculation (`LEPSILON = True`, `IBRION = 8`, `NSW = 1`).

- **GGA-PBE electronic contribution.** Run the single GGA-PBE response calculation directly in `dielectric`. Extract both tensors from this run, including local-field effects in the electronic tensor.

- **Hybrid-DFT electronic contribution.** Obtain the ionic tensor in `dielectric/ionic`. In `dielectric/electronic`, keep the structure fixed with `IBRION` and `NSW` unset, leave `LEPSILON` unset, and use `LOPTICS = True`. Set `NEDOS = 4000` as a starting value for the optical frequency grid and set `NBANDS` to twice the value used in the DOS calculation. Extract the real electronic tensor in the zero-frequency limit, without local-field effects.

Report the full electronic and ionic tensors separately and their sum:

$$
\boldsymbol{\varepsilon}_{\mathrm{static}}
=
\boldsymbol{\varepsilon}_{\mathrm{electronic}}
+
\boldsymbol{\varepsilon}_{\mathrm{ionic}}.
$$

State whether the electronic contribution is calculated with GGA-PBE or hybrid DFT. Report the tensors in the Cartesian frame of the primitive cell.

Pass both full tensors and their Cartesian-frame information to [Postprocessing and defect formation energies](../postprocessing/SKILL.md).

## References

- [Baroni et al. (2001), density-functional perturbation theory](https://doi.org/10.1103/RevModPhys.73.515)
- [Gajdoš et al. (2006), optical response](https://doi.org/10.1103/PhysRevB.73.045112)
