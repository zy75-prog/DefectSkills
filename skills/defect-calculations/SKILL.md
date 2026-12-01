---
name: defect-calculations
description: "Generate defect and bulk supercells, select charge states, screen interstitials, and run DefectSkills relaxations and statics."
---

# Defect supercells, screening, and calculations

Use the final relaxed primitive cell and confirmed calculation settings from [Double relaxation](../unitcell-relaxation/SKILL.md), with the research scope from [Workflow setup](../workflow-setup/SKILL.md). Apply the [shared execution and recovery rules](../workflow-setup/SKILL.md#execution-and-completion).

## Defect supercell creation

Before generating defect configurations, ask the user to specify:

- **Supercell size:** Ask whether to use a supercell containing over 200 atoms (default) or specify an optional supercell matrix. For the default option, generate candidate supercell matrices containing more than 200 atoms. Report each matrix, atom count, and three lattice-vector lengths; recommend a candidate with similar lattice-vector lengths without an unnecessary increase in atom count, and wait for user confirmation.
- **Charge states:** Ask whether to use `doped` recommendations (default) for all requested defect species or user-specified charge states. If `doped` recommendations are selected, apply them without asking about each species separately. Otherwise, ask about each explicitly identified defect species one at a time, accepting an explicit integer list or an inclusive integer range, and wait for the user's choice before asking about the next species. Use only supplied list entries (e.g., $[-2,0,+2]$), or every integer in the inclusive range (e.g., $-2$ through $+2$). Apply the selected charge states to all symmetry-inequivalent sites of that defect species unless the user specifies otherwise.

Using `pymatgen`, transform the final relaxed primitive cell into the corresponding conventional cell and record the primitive-to-conventional mapping. Verify the transformed structure before constructing the defect supercell. Use `pymatgen-analysis-defects` to construct a supercell from this conventional cell, typically containing more than 200 atoms and having similar lengths along all three lattice directions. Generate symmetry-distinct vacancies, antisites, and substitutions for the requested defect types and dopant species, removing symmetry-equivalent duplicates. Generate interstitial trial sites as described in the screening step below.

Record all site multiplicities per primitive cell, consistent with the primitive-cell DOS and volume used for the thermodynamic analysis in [Defect thermodynamics](../defect-thermodynamics/SKILL.md). For vacancies, antisites, and substitutions generated from the conventional cell, divide the `pymatgen` multiplicity by the conventional-to-primitive cell-size ratio and verify that the result is an integer.

For the neutral defect-free supercell, place the relaxation inputs in `defect/relaxation/bulk`, without charge-state subfolders. Relax the atomic positions at fixed lattice vectors (`ISIF = 2`). After the relaxation has converged, use its final structure to prepare the matching static inputs in `defect/static/bulk`. Use the same supercell lattice as for the defect calculations.

When the user chooses the default recommendation option, use `doped` to estimate charge states from the host and defect oxidation states. Use the recommended charge states with $|q|\leq4$, include the neutral state, and exclude states with $|q|>4$. Do not otherwise add or remove charge states autonomously. Follow user-selected states and record each defect's final list and exceptions. Set $N_{\mathrm{elect}} = N_{\mathrm{neutral}} - q$ for `NELECT` using the valence-electron counts of the selected pseudopotentials, where positive $q$ denotes electron removal and negative $q$ denotes electron addition.

The defect naming and charge-state folder conventions follow PyCDT. Under `defect/relaxation`, name defect folders as follows:

- Vacancies: `vac_<index>_<species>`.
- Antisites: `as_<index>_<species_A>_on_<species_B>`, where species A replaces species B.
- Substitutions: `<dopant>_<index>_<species>`.

The index distinguishes symmetry-inequivalent sites and starts at 1 without leading zeros. Name charge-state folders `charge_<q>`, where `<q>` is the integer charge written without a leading plus sign. For example, use `charge_-1`, `charge_0`, and `charge_1`.

For each requested intrinsic or dopant interstitial species, create an `inter_<species>` folder under `defect/relaxation` with the following subfolders:

- `PBE_screening`: Name symmetry-distinct trial sites `site_1`, `site_2`, etc., and randomly generated trial sites `random_1`, `random_2`, etc. Indices identify starting sites, not energy ranks. Put charge-state subfolders within each trial.
- `hybrid_relaxation`: Copy selected PBE-relaxed structures into matching trial and charge-state subfolders, retaining `site_<index>` or `random_<index>` names and charge-state labels.

Create and maintain `defect/defect_metadata.json` to record defect identifiers, defect sites in the supercell and their mappings to the primitive cell where defined, selected charge states, atomic composition changes, site multiplicities per primitive cell, and the primitive-cell volume.

## Input validation and execution

Before submitting any defect-stage calculation, generate and validate the complete initial relaxation-input hierarchy, including the defect-free supercell, all requested vacancy, antisite, and substitution configurations in every selected charge state, and all PBE-screening interstitial trial configurations in every selected charge state. Only after this hierarchy is complete should any of these calculations be submitted. Generate HSE06 interstitial inputs only after PBE screening is complete, and generate static inputs only after the corresponding relaxations have converged.

Apply the read-only pre-submission check in [shared execution and recovery rules](../workflow-setup/SKILL.md#execution-and-completion).

## Interstitial low-energy configuration search

Identify trial interstitial sites in the unit cell using the Voronoi analysis implemented in `pymatgen-analysis-defects`. Explicitly check for unoccupied tetrahedral and octahedral environments where present, verifying their local coordination geometry. Use `pymatgen` symmetry analysis to remove equivalent sites and exclude occupied sites before mapping candidates into the supercell. Include these candidates in `PBE_screening`.

For each requested intrinsic or dopant interstitial species, generate five additional random trial sites directly in the defect-free supercell. Choose every proposed site randomly from anywhere in the supercell, without allowing previous trial sites to influence later choices. Reject a proposed site if its distance to any host atom is less than $\max[0.5\,(r_{\mathrm{interstitial}}+r_{\mathrm{host}}),\,1.0~\text{Å}]$, where the radii are covalent radii. Do not impose a minimum distance between different random trial sites. Use and record a reproducible random seed for each interstitial species, together with the number of attempts, accepted fractional coordinates in the defect-free supercell, and minimum host-atom distances. Stop after 1000 attempts; if five acceptable sites are not obtained, report the accepted sites and ask the user how to proceed.

For each selected charge state, relax all trial structures following [Defect relaxation](#defect-relaxation), but use GGA-PBE instead of HSE06. Remove `LHFCALC`, `HFSCREEN`, `AEXX`, `PRECFOCK`, and any other hybrid-only settings; retain the remaining defect-relaxation settings. Perform only one relaxation per trial configuration and charge state, without a subsequent static calculation.

Rank the relaxed trial configurations by energy and check structural equivalence. For each charge state, select the two lowest-energy structurally distinct configurations for HSE06 relaxation, or one if only one remains. Preserve their trial names and PBE source mappings.

## Defect relaxation

Relax vacancies, antisites, substitutions, and the selected interstitial configurations. Retain the target material's hybrid-functional settings, pseudopotentials, and numerical settings unless specified below.

For a given defect, use the same POTCAR, KPOINTS, and INCAR settings across charge states, apart from `NELECT`, which has already been set for each charge state. For vacancies, antisites, and substitutions, start each charge state from the same generated structure for that defect site. In PBE interstitial screening, start all charge states of each trial from the same trial structure. For HSE06 interstitial relaxations, use the PBE-relaxed structures selected for each charge state.

Use Γ-only *k*-point sampling with a Γ-centered $1\times1\times1$ mesh and zero shift. A sufficiently large supercell is needed to limit interactions between periodic defect images and support Γ-only sampling. Use the VASP executable `vasp_gam` when supported by the installed build and calculation settings.

Perform spin-polarized calculations (`ISPIN = 2`), and switch off symmetry (`ISYM = 0`) to allow symmetry-breaking defect relaxations. Initialize every atom with a magnetic moment of $0.6\,\mu_{\mathrm{B}}$, using `MAGMOM = N*0.6`, where `N` is the number of atoms in the supercell and must be replaced with that integer.

Relax atomic positions while keeping the supercell lattice fixed (`ISIF = 2`), with a force convergence criterion of 0.01 eV/Å. To limit computational cost, perform one relaxation per configuration and charge state.

Given the high computational cost of hybrid-functional defect relaxations, use `PRECFOCK = Fast`, a total-energy convergence criterion of $10^{-5}$ eV, `LREAL = Auto`, and Gaussian smearing with a width of 0.05 eV.

After the HSE06 relaxations, for each retained interstitial configuration, including those originating from random trials, identify its final site using `pymatgen-analysis-defects` and determine its primitive-cell multiplicity using a `doped` interstitial defect object. For a split interstitial or another configuration that cannot be represented reliably as one interstitial site, set the multiplicity to 1 as a simplifying approximation and record both this approximation and the absence of a unique primitive-cell site mapping. Random-trial counts are not multiplicities.

## Defect static calculation

For each converged HSE06 defect relaxation, use the final CONTCAR as the POSCAR for the corresponding static calculation. Use the INCAR from the same relaxation with the changes specified below. Remove the inherited `IBRION`, `NSW`, `EDIFFG`, and `ISIF` settings. Use a total-energy convergence criterion of $10^{-6}$ eV, `LREAL = False`, and Gaussian smearing with a width of 0.01 eV (to limit smearing-induced fractional occupations). Output the wavefunctions (`LWAVE = True`), charge density (`LCHARG = True`), and orbital projections (`LORBIT = 11`). Apply matching static settings to the defect-free supercell.

Write the electrostatic potential (`LVHAR = True`) to LOCPOT. The Kumagai–Oba correction uses atomic-site electrostatic potentials written to OUTCAR by default; preserve the corresponding OUTCAR files for both defect-free and defect supercells. Retain LOCPOT only to support an optional FNV comparison.

Run all defect and defect-free supercell static calculations in their designated subfolders under `defect/static`, mirroring the folder names and hierarchy under `defect/relaxation`. Retain `charge_<q>` subfolders and, for interstitials, `hybrid_relaxation` with the original `site_<index>` or `random_<index>` subfolders. Exclude relaxation and PBE-screening calculations and omit `continue_n` from all static paths. For example, a converged `defect/relaxation/<defect>/charge_0/continue_1/CONTCAR` can supply `defect/static/<defect>/charge_0/POSCAR`. Record the actual source path and verify that each run is static and electronically converged.

Pass the completed static hierarchy, relaxation source paths, `defect_metadata.json`, and primitive-to-conventional mapping to [Postprocessing and defect formation energies](../postprocessing/SKILL.md).

## References

- [Ong et al. (2013), pymatgen](https://doi.org/10.1016/j.commatsci.2012.10.028)
- [Shen and Varley (2024), pymatgen-analysis-defects](https://doi.org/10.21105/joss.05941)
- [Kavanagh et al. (2024), doped](https://doi.org/10.21105/joss.06433)
- [Broberg et al. (2018), PyCDT](https://doi.org/10.1016/j.cpc.2018.01.004)
- [Kumagai and Oba (2014), finite-size correction](https://doi.org/10.1103/PhysRevB.89.195205)
- [Freysoldt et al. (2009), FNV correction](https://doi.org/10.1103/PhysRevLett.102.016402)
