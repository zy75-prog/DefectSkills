---
name: scientific-validation
description: Assess the reliability of postprocessed DefectSkills results and identify warranted follow-up on corrections, charge states, transition levels, and metastable configurations. Use after the researcher opts in.
---

# Scientific validation and follow-up

Apply this optional assessment after the planned point-defect calculations and [postprocessing](../postprocessing/SKILL.md) are complete and the researcher has agreed to use it. The checks address common reliability issues. Use scientific judgment in the material's physical context, consider other issues when warranted by the evidence, and explain the basis for each decision. Follow the standalone [Scientific validation and follow-up guide (PDF)](../../scientific-validation/defectskills_validation_section.pdf).

## Electrostatic correction and potential alignment

When the Kumagai–Oba correction is used, assess each charged defect. Inspect the atomic-site potential plots and generate them from `pydefect` correction data if needed. At each matched site, subtract the defect-free supercell potential and the model-charge potential from the charged-defect supercell potential. Check whether the residual is approximately constant across the far-field sampling region. Assess whether the supercell contains the localized defect charge and provides enough far-field sites for a reliable average.

If the residual varies systematically or sampling is inadequate, keep the affected results provisional and first test the sensitivity of the average to physically justified sampling choices. Propose a larger supercell only if the current cell lacks a reliable far-field region.

## Charge-state completeness

The initial charge set may be limited by the default $|q|\leq4$ cutoff or by user restrictions. Use existing electron-counting and electronic-structure evidence to identify plausible missing states. Use the valence-band maximum (VBM) and conduction-band minimum (CBM) of the matching defect-free supercell as the bulk band edges.

- At the lowest calculated charge $q_{\min}$, check whether an empty defect-centered gap state supports adding an electron and testing $q_{\min}-1$.
- At the highest calculated charge $q_{\max}$, check whether an occupied defect-centered gap state supports removing an electron and testing $q_{\max}+1$.

Examine band-edge character and localization as needed. Report proposed additions, including states outside the initial range, for researcher authorization.

## Charge-transition level validation

On the lower formation-energy envelope within the host band gap, check for donor $(+/0)$ levels near the host valence-band maximum and acceptor $(0/-)$ levels near the host conduction-band minimum. For these levels, inspect the occupations and electronic-state character of both participating charge states to assess whether the charge change involves an unbound host-band carrier. Report unresolved cases. Record confirmed unbound-carrier transitions and exclude them from reported defect ionization levels.

## Metastable-configuration detection

Assess whether a relaxation at a given charge state may have converged to a metastable configuration. Retain calculated charge states even if they never appear on the lower formation-energy envelope. Apply the check separately to each vacancy, antisite, or substitution whose charge states share a common unrelaxed structure. Exclude interstitials from this check.

Use consistent atom ordering and periodic-image mapping, remove rigid translation, and compare the local geometries. For each charge state, calculate the mass-weighted displacement from the common reference.

$$
\Delta Q(q)=\left[\sum_i m_i\left|\mathbf{R}_i(q)-\mathbf{R}_i^{\mathrm{ref}}\right|^2\right]^{1/2}.
$$

Here $m_i$ is the mass of atom $i$, and $\mathbf{R}_i(q)$ and $\mathbf{R}_i^{\mathrm{ref}}$ are its relaxed and reference positions. Use a large difference in $\Delta Q$ between neighboring charge states as a flag for possible trapping. Inspect the local symmetry and identify the atoms involved in any reconstruction.

For example, if $q=-1$ or $q=+1$ shows a pronounced reconstruction while $q=0$ remains close to the reference, propose relaxing $q=0$ from the reconstructed geometry. If $q=0$ reconstructs while $q=-1$ or $q=+1$ remains close to the reference, propose relaxing the affected charge state from the $q=0$ geometry. For authorized tests, preserve the lattice, atom order, and target-charge calculation settings. If trapping is suspected and no suitable starting geometry is available, report the assessment as unresolved.

After an authorized follow-up relaxation, align the original and follow-up structures relaxed at the same charge with matching settings. Compare atomic displacements, local coordination, symmetry, and spin state, accounting for numerical relaxation tolerances. Treat distinct configurations as nearly degenerate when their energy difference is within the estimated numerical uncertainty. When the difference exceeds that uncertainty, report the lower-energy structure as the best ground-state candidate found and classify the higher-energy structure as metastable if it is a relaxed local minimum. Retain both results.

## Audit outcome and follow-up

Assign each applicable check `PASS`, `FAIL`, or `UNRESOLVED`. For each failed or unresolved check, record the affected defect and charge state or transition, the evidence, the decision, the proposed or authorized follow-up, and the downstream files and results requiring updates. Preserve the original calculations. Obtain researcher authorization before performing any follow-up calculation and refer unresolved scientific decisions to the researcher.

After an accepted change to a correction, charge set, or structure, regenerate the affected [formation energies and transition levels](../postprocessing/SKILL.md), [concentrations](../defect-thermodynamics/SKILL.md), and [backup files](../data-backup/SKILL.md). Repeat the scientific audit. Complete it only when all applicable checks pass and no required follow-up remains unresolved.

## References

- [Kumagai and Oba (2014), finite-size correction](https://doi.org/10.1103/PhysRevB.89.195205)
- [Kumagai et al. (2021), pydefect](https://doi.org/10.1103/PhysRevMaterials.5.123803)
- [Alkauskas et al. (2014), mass-weighted displacement](https://doi.org/10.1103/PhysRevB.90.075202)
