---
name: defect-thermodynamics
description: "Compute equilibrium and quenched defect and carrier concentrations and Fermi levels with py-sc-fermi for each DefectSkills stability vertex."
---

# Defect thermodynamics

Use the matched charge and formation-energy lists from [Postprocessing and defect formation energies](../postprocessing/SKILL.md), the unit-cell electronic data from [Unit-cell DOS](../unitcell-dos/SKILL.md), and the site multiplicities from [Defect calculations](../defect-calculations/SKILL.md).

Ask the user to confirm the suggested synthesis temperature of 1000 K and quench target temperature of 300 K, or specify alternatives.

If provided, use `defect_thermodynamics.py` as a reference, following [Optional supporting files](../workflow-setup/SKILL.md#optional-supporting-files). Use `py-sc-fermi` to determine the self-consistent Fermi level and equilibrium defect and carrier concentrations under charge neutrality at the synthesis temperature for each chemical-potential vertex. For each defect, supply aligned lists of charge states and formation energies at the VBM with that vertex's chemical potentials. Supply site multiplicities and set the charge-state degeneracies to 1 as a simplifying approximation.

Reuse the unit-cell DOS and fundamental gap. Reference the DOS energies to the unit-cell VBM once and use the defect formation energies directly, since they already include the supercell VBM. Supply `DOS(...)` with `dos`, `edos`, `bandgap`, `nelect`, and `spin_polarised` from the unit-cell calculation. Supply that cell volume separately and use site multiplicities on the same cell basis.

Then quench to the specified target temperature, freezing the total concentration of each defect species while allowing its charge states and the electron and hole concentrations to re-equilibrate under charge neutrality. At each chemical-potential vertex, report and plot the defect concentrations, electron and hole concentrations, and Fermi level relative to the VBM at both the synthesis and quench temperatures.

## References

- [Squires et al. (2023), py-sc-fermi](https://doi.org/10.21105/joss.04962)
- [Buckeridge (2019), defect and carrier equilibria](https://doi.org/10.1016/j.cpc.2019.06.017)
