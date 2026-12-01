---
name: unitcell-dielectric
description: "Calculate the primitive-cell electronic and ionic dielectric tensors for DefectSkills charged-defect corrections."
---

# Dielectric constant

Use the final relaxed cell from [Double relaxation](../unitcell-relaxation/SKILL.md) and the inputs and mesh from [Unit-cell DOS](../unitcell-dos/SKILL.md). Apply the [shared execution and recovery rules](../workflow-setup/SKILL.md#execution-and-completion).

Use the final relaxed primitive-cell structure and the DOS inputs, with the changes specified below. Remove the inherited `NEDOS` setting, set `SIGMA = 0.01` eV, and retain the DOS *k*-point mesh for both electronic and ionic contributions. For GGA-PBE calculations, remove `LHFCALC`, `HFSCREEN`, `AEXX`, `PRECFOCK`, and any other hybrid-DFT settings. Leave `LREAL` unset, remove the force convergence criterion, and tighten the total-energy convergence criterion to $10^{-8}$ eV.

- **Electronic contribution:** Ask the user whether to use GGA-PBE (default) or the target hybrid functional to calculate the electronic contribution. For GGA-PBE, do not perform a separate electronic calculation; extract the electronic tensor including local-field effects from the combined GGA-PBE calculation described under the ionic contribution below. For hybrid DFT, create `dielectric/electronic`, keep the structure fixed with `IBRION` and `NSW` unset, leave `LEPSILON` unset, and use `LOPTICS = True`. Set `NEDOS = 4000` as a starting value for the optical frequency grid. Set `NBANDS` to twice the value used in the DOS calculation and extract the real tensor in the zero-frequency limit, without local-field effects.

- **Ionic contribution:** Use GGA-PBE with density-functional perturbation theory (`LEPSILON = True`, `IBRION = 8`, `NSW = 1`) to obtain the ionic contribution to the static dielectric tensor. When GGA-PBE is selected for the electronic contribution, perform this single combined calculation directly in `dielectric`, do not create `electronic` or `ionic` subfolders, and extract both the electronic and ionic tensors from the same calculation. When hybrid DFT is selected for the electronic contribution, perform the GGA-PBE ionic calculation in `dielectric/ionic`; the separate hybrid calculation is performed in `dielectric/electronic`. This is a response calculation, not a structural relaxation.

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

- [Gajdoš et al. (2006), optical response](https://doi.org/10.1103/PhysRevB.73.045112)
- [Baroni et al. (2001), density-functional perturbation theory](https://doi.org/10.1103/RevModPhys.73.515)
