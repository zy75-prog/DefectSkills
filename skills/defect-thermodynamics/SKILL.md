---
name: defect-thermodynamics
description: "Compute equilibrium and quenched defect and carrier concentrations and Fermi levels with py-sc-fermi for each DefectSkills stability vertex."
---

# Defect thermodynamics

Use the matched charge and formation-energy lists from [Postprocessing and defect formation energies](../postprocessing/SKILL.md), the unit-cell electronic data from [Unit-cell DOS](../unitcell-dos/SKILL.md), and the site multiplicities from [Defect calculations](../defect-calculations/SKILL.md).

Ask the user to confirm the suggested synthesis temperature of 1000 K and quench target temperature of 300 K, or specify alternatives.

If provided, use `defect_thermodynamics.py` as a reference, following the shared reference-script guidance. Use `py-sc-fermi` to determine the self-consistent Fermi level and equilibrium defect and carrier concentrations under charge neutrality conditions at the specified synthesis temperature for each chemical-potential vertex. Supply each defect's matched charge-state and previously calculated formation-energy lists at the VBM, including chemical-potential contributions; site multiplicities; and charge-state degeneracies (set to 1 as a simplifying approximation). Reuse the unit-cell DOS and fundamental gap, referencing the DOS energies to the unit-cell VBM only once. Supply `DOS(...)` with `dos`, `edos`, `bandgap`, `nelect`, and `spin_polarised` from that calculation. Supply its cell volume separately and use site multiplicities on the same cell basis. Report Fermi levels relative to the VBM. The supercell VBM is already included in the formation energies; no recalculation or matching of the two numerical VBM values is needed.

Then quench to the specified target temperature, freezing the total concentration of each defect species while allowing its charge states and the electron and hole concentrations to re-equilibrate under charge neutrality conditions. Report and visualize the defect and carrier concentrations and Fermi level at the synthesis temperature and after quenching for each vertex.

Use the reference-script guidance in [Optional supporting files](../workflow-setup/SKILL.md#optional-supporting-files).

## References

- [Squires et al. (2023), py-sc-fermi](https://doi.org/10.21105/joss.04962)
- [Buckeridge (2019), defect and carrier equilibria](https://doi.org/10.1016/j.cpc.2019.06.017)
