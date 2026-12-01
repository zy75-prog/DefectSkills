---
name: defect-calculations
description: "Generate defect and bulk supercells, select charge states, screen interstitials, and run DefectSkills relaxations and statics."
---

# Defect supercells, screening, and calculations

Use the final relaxed primitive cell and confirmed calculation settings from [Unit-cell relaxation](../unitcell-relaxation/SKILL.md), with the research scope from [Workflow setup](../workflow-setup/SKILL.md). Apply the [shared execution and recovery rules](../workflow-setup/SKILL.md#execution-and-completion).

## Defect supercell creation

Before generating defect configurations, ask the user to specify:

- **Supercell size:** Ask whether the user wants candidate supercells with more than 200 atoms (default) or wishes to supply a supercell matrix. For the default option, generate matrices that meet the atom-count criterion. Report each matrix, atom count, and three lattice-vector lengths; recommend a candidate with similar lattice-vector lengths without an unnecessary increase in atom count, and wait for user confirmation.
- **Charge states:** Ask whether to use `doped` recommendations (default) for all requested defect species or user-specified charge states. If `doped` recommendations are selected, apply them without asking about each species separately. Otherwise, ask about each explicitly identified defect species one at a time, accepting an explicit integer list or an inclusive integer range, and wait for the user's choice before asking about the next species. Use only supplied list entries (e.g., $[-2,0,+2]$), or every integer in the inclusive range (e.g., $-2$ through $+2$). Apply the selected charge states to all symmetry-inequivalent sites of that defect species unless the user specifies otherwise.

Using `pymatgen`, transform the final relaxed primitive cell into the corresponding conventional cell and record the primitive-to-conventional mapping, including the Cartesian rotation from the primitive frame to the conventional frame if their orientations differ. Verify the transformed structure before constructing the defect supercell. Use `pymatgen-analysis-defects` to construct a supercell from this conventional cell, using the matrix supplied or confirmed by the user. Generate symmetry-distinct vacancies, antisites, and substitutions for the requested defect types and dopant species, removing symmetry-equivalent duplicates. Generate interstitial trial sites as described in the screening step below.

Record all site multiplicities per primitive cell, consistent with the primitive-cell DOS and volume used for the thermodynamic analysis in [Defect thermodynamics](../defect-thermodynamics/SKILL.md). For vacancies, antisites, and substitutions generated from the conventional cell, divide the `pymatgen` multiplicity for the conventional cell by the number of primitive cells in that conventional cell and verify that the result is an integer.

Place the neutral defect-free supercell relaxation inputs directly in `defect/relaxation/bulk`. Use the same supercell lattice as for the defect calculations.

When the user chooses the default recommendation option, use `doped` to estimate charge states from the host and defect oxidation states. Retain the recommended states with $|q|\leq4$ and include the neutral state. Do not otherwise add or remove charge states autonomously. Follow user-selected states and record each defect's final list and exceptions. Set `NELECT` to $N_{\mathrm{neutral}} - q$, where $N_{\mathrm{neutral}}$ is the sum of the pseudopotential valence-electron counts over the atoms present in that defect configuration. Positive $q$ denotes electron removal and negative $q$ denotes electron addition.

The defect naming and charge-state folder conventions follow PyCDT. Under `defect/relaxation`, name defect folders as follows:

- Vacancies: `vac_<index>_<species>`.
- Antisites: `as_<index>_<species_A>_on_<species_B>`, where species A replaces species B.
- Substitutions: `<dopant>_<index>_<species>`, where the dopant replaces the named host species.

The index distinguishes symmetry-inequivalent sites and starts at 1 without leading zeros. Name charge-state folders `charge_<q>`, where `<q>` is the integer charge written without a leading plus sign. For example, use `charge_-1`, `charge_0`, and `charge_1`.

For each requested intrinsic or dopant interstitial species, create an `inter_<species>` folder under `defect/relaxation` with the following subfolders:

- `PBE_screening`: Name symmetry-distinct trial sites `site_1`, `site_2`, etc., and randomly generated trial sites `random_1`, `random_2`, etc. Indices identify starting sites, not energy ranks. Put charge-state subfolders within each trial.
- `hybrid_relaxation`: Use the same trial and charge-state folder names as in `PBE_screening` for the selected configurations.

Create and maintain `defect/defect_metadata.json` to record defect identifiers, defect sites in the supercell and their mappings to the primitive cell where defined, selected charge states, atomic composition changes, site multiplicities per primitive cell, and the primitive-cell volume.

## Defect-stage submission order

Before submitting any defect-stage calculation, generate and validate the complete initial relaxation-input hierarchy using the pre-submission checks in [Workflow setup](../workflow-setup/SKILL.md). Include the defect-free supercell, all requested vacancy, antisite, and substitution configurations, and all interstitial screening trials. Prepare inputs for each defect configuration or trial in every selected charge state. Prepare interstitial inputs for the target hybrid functional only after screening is complete, and prepare static inputs only after the corresponding relaxations have converged.

## Interstitial low-energy configuration search

Identify trial interstitial sites in the unit cell using the Voronoi analysis implemented in `pymatgen-analysis-defects`. Explicitly check for unoccupied tetrahedral and octahedral environments where present, verifying their local coordination geometry. Use `pymatgen` symmetry analysis to remove equivalent sites and exclude occupied sites before mapping candidates into the supercell. Include these candidates in `PBE_screening`.

For each requested intrinsic or dopant interstitial species, generate five additional random trial sites directly in the defect-free supercell. Choose every proposed site randomly from anywhere in the supercell, without allowing previous trial sites to influence later choices. Reject a proposed site if its distance to any host atom is less than $\max[0.5\,(r_{\mathrm{interstitial}}+r_{\mathrm{host}}),\,1.0~\text{Å}]$, where the radii are covalent radii. Do not impose a minimum distance between different random trial sites. Use and record a reproducible random seed for each interstitial species, together with the number of attempts, accepted fractional coordinates in the defect-free supercell, and minimum host-atom distances. For each interstitial species, stop after accepting five sites or making 1000 attempts, whichever comes first. If fewer than five sites are accepted, report them and ask the user how to proceed.

For each trial, start all selected charge states from the same trial structure. Use GGA-PBE with the shared relaxation settings in [Defect relaxation](#defect-relaxation). Remove `LHFCALC`, `HFSCREEN`, `AEXX`, `PRECFOCK`, and any other hybrid-only settings. The screening runs end with relaxation.

For each interstitial species and charge state separately, rank the converged PBE trials by energy and check them for structural equivalence. Select the two lowest-energy structurally distinct configurations for hybrid relaxation, or the sole configuration if only one distinct structure remains. Preserve their trial names and PBE source mappings.

## Defect relaxation

Use the target material's pseudopotentials and numerical settings except where specified below. Use its hybrid functional for vacancies, antisites, substitutions, and the interstitial configurations retained after screening.

For a given defect, use the same POTCAR, KPOINTS, and INCAR settings across charge states, apart from `NELECT`. For vacancies, antisites, and substitutions, start each charge state from the same generated structure for that defect site. For interstitial relaxations with the target hybrid functional, use the PBE-relaxed structures selected for each charge state.

Use Γ-only *k*-point sampling with a Γ-centered $1\times1\times1$ mesh and zero shift. A sufficiently large supercell is needed to limit interactions between periodic defect images and support Γ-only sampling. Use the VASP executable `vasp_gam` when supported by the installed build and calculation settings.

Perform spin-polarized calculations (`ISPIN = 2`), and switch off symmetry (`ISYM = 0`) to allow symmetry-breaking defect relaxations. Initialize every atom with a magnetic moment of $0.6\,\mu_{\mathrm{B}}$, using `MAGMOM = N*0.6`, where `N` is the number of atoms in the supercell and must be replaced with that integer.

Keep the lattice fixed (`ISIF = 2`) in both defect and defect-free supercell relaxations. Use the general relaxation settings in [Workflow setup](../workflow-setup/SKILL.md), with a total-energy convergence criterion of $10^{-5}$ eV, `LREAL = Auto`, and Gaussian smearing with a width of 0.05 eV. For hybrid runs, use `PRECFOCK = Fast`. To limit computational cost, perform one relaxation per configuration and charge state, with continuations as needed.

For each retained interstitial configuration, including those originating from random trials, identify the site occupied after relaxation with the target hybrid functional using `pymatgen-analysis-defects` and determine its primitive-cell multiplicity using a `doped` interstitial defect object. For a split interstitial or another configuration that cannot be represented reliably as one interstitial site, set the multiplicity to 1 as a simplifying approximation and record both this approximation and the absence of a unique primitive-cell site mapping. Random-trial counts are not multiplicities.

## Defect static calculation

For each defect configuration and charge state, prepare one static calculation after its hybrid relaxation converges. Prepare the matching static reference from the converged defect-free supercell. Use the CONTCAR and INCAR from the run that reached convergence, including a continuation when applicable. Copy CONTCAR to POSCAR, record the source path, and modify the static INCAR as follows. Remove `IBRION`, `NSW`, `EDIFFG`, and `ISIF`. Use a total-energy convergence criterion of $10^{-6}$ eV, `LREAL = False`, and Gaussian smearing with a width of 0.01 eV to limit smearing-induced fractional occupations. Apply the static output settings in [Workflow setup](../workflow-setup/SKILL.md).

Preserve the defect and defect-free OUTCAR files, which contain the atomic-site electrostatic potentials used by the Kumagai–Oba correction. Write the electrostatic potential (`LVHAR = True`) to LOCPOT and retain it only for an optional Freysoldt–Neugebauer–Van de Walle (FNV) comparison.

Run the defect-free static calculation in `defect/static/bulk`. For defects, mirror the original relaxation hierarchy under `defect/static`, retaining `charge_<q>` and, for interstitials, `hybrid_relaxation` with its original `site_<index>` or `random_<index>` subfolders. Omit `continue_n` and `PBE_screening` branches from the static hierarchy. Verify that each run is static and meets the completion criteria in [Workflow setup](../workflow-setup/SKILL.md).

Pass the completed static hierarchy, relaxation source paths, `defect_metadata.json`, and primitive-to-conventional mapping to [Postprocessing and defect formation energies](../postprocessing/SKILL.md).

## References

- [Ong et al. (2013), pymatgen](https://doi.org/10.1016/j.commatsci.2012.10.028)
- [Shen and Varley (2024), pymatgen-analysis-defects](https://doi.org/10.21105/joss.05941)
- [Kavanagh et al. (2024), doped](https://doi.org/10.21105/joss.06433)
- [Broberg et al. (2018), PyCDT](https://doi.org/10.1016/j.cpc.2018.01.004)
- [Kumagai and Oba (2014), finite-size correction](https://doi.org/10.1103/PhysRevB.89.195205)
- [Freysoldt et al. (2009), FNV correction](https://doi.org/10.1103/PhysRevLett.102.016402)
