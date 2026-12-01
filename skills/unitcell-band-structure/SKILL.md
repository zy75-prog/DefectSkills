---
name: unitcell-band-structure
description: "Generate and assess a self-consistent hybrid band structure and compare its band edges and gap with the DefectSkills dense DOS mesh."
---

# Hybrid band structure

Use the final relaxed cell from [Double relaxation](../unitcell-relaxation/SKILL.md). Use the `INCAR`, weighted mesh, and band-edge data from the converged [Unit-cell DOS](../unitcell-dos/SKILL.md) calculation. Apply the [shared execution and recovery rules](../workflow-setup/SKILL.md#execution-and-completion).

Run the band-structure calculation in `band` directly under the calculation root. Remove `NEDOS` from the inherited `INCAR` and set `SIGMA = 0.01` eV. Generate a SeeK-path high-symmetry path using `sumo`, combining zero-weight path points with the weighted *k* points from the converged DOS calculation. Ensure the path coordinates use the same reciprocal basis as `POSCAR`. Use a self-consistent hybrid calculation with the shared electronic initialization settings. Do not set `ICHARG = 11`. Verify convergence of the path eigenvalues. Plot the bands with energies referenced to the VBM. Compare the VBM, CBM, and band gap extracted from the eigenvalues and occupations of the band structure and dense-grid DOS calculations, using a consistent energy reference. Report their differences and the *k*-point locations of the band extrema, distinguishing zero-weight path points from weighted mesh points. Present the comparison to the user and await a decision on whether to accept the dense-grid band edges and gap or perform further calculations before postprocessing.

## References

- [Hinuma et al. (2017), SeeK-path](https://doi.org/10.1016/j.commatsci.2016.10.015)
- [Ganose et al. (2018), sumo](https://doi.org/10.21105/joss.00717)
