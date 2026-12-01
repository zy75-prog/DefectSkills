---
name: workflow-setup
description: "Set up a DefectSkills study and apply its shared VASP preflight, convergence, continuation, and restart rules."
---

# DefectSkills workflow setup

Use this skill before starting a DefectSkills study. Apply the execution, completion, and recovery rules to every calculation stage.

## Research scope and environment

[User decision points (Figure 2)](../../figures/user_decisions.pdf)

**User interaction.** Present questions one at a time using an interactive question window when available, with suggested choices and an option for a custom response.

**Environment and prerequisites.** Ask the user for the computing cluster, Python virtual environment, VASP executable and launch command, scheduler submission script, and absolute path to the parent directory of the calculation root.

Verify environment activation and the availability of `pydefect`, `doped`, `pymatgen`, `pymatgen-analysis-defects`, `py-sc-fermi`, `sumo`, and `mp-api`. Modifying any existing Python environment, including installing, upgrading, downgrading, or removing packages, is strictly forbidden without explicit user approval. If no suitable environment exists, ask whether to create a Python virtual environment named `defectskills` in a user-specified directory and install these packages in it.

Confirm that VASP is accessible and that the launch command is compatible with the installed build. Check that the submission script specifies the allocation account, queue or partition, CPU or GPU resources, nodes, tasks, and wall-time limit, and complies with cluster resource policies.

Confirm the path to the licensed pseudopotential library and verify that the required datasets are available. Construct `POTCAR` by directly concatenating the original library datasets in `POSCAR` species order. Preserve the original bytes throughout, including whitespace, and add no separators or newlines. Verify byte-for-byte agreement with direct library concatenation before submission. Any access by LLMs to VASP source code or pseudopotential datasets must comply with VASP licensing and AI-use guidelines.

**Target material and research scope.** Ask the user to specify the material's chemical formula and an available identifier (e.g., Materials Project ID). Obtain its unit-cell structure from a supplied CIF or `POSCAR` file or a materials database, and confirm the crystal phase with the user. Ask whether to study intrinsic defects, dopants, or both. Ask which intrinsic defect types to include (any combination of vacancies, antisites, and interstitials) and which dopant species to study, as applicable. For each dopant, ask whether to consider substitutional sites, interstitial sites, or both. For simplicity, this computational protocol focuses on semiconductors and insulators without magnetic elements and neglects spin–orbit coupling (SOC). Users may extend it to magnetic materials or include SOC by specifying the corresponding settings and workflow modifications.

## Folder hierarchy

Within the user-specified absolute parent directory, create a calculation root named using the target material's plain-text chemical formula (for example, `BaCd2P2`) and report its absolute path. If this directory already exists and is nonempty, do not modify or reuse it without explicit user approval. Create the following sibling folders directly under the calculation root as needed:

- `unitcell`: Unit-cell structural relaxations in `relax_1` and `relax_2` subfolders.
- `dielectric`: Electronic and ionic dielectric tensors for charged-defect corrections.
- `dos`: Unit-cell electronic density of states (DOS) for defect thermodynamics.
- `band`: Unit-cell band structure along high-symmetry paths.
- `phase_diagram`: Competing-phase calculations and chemical-potential stability analysis.
- `defect`: Matching `relaxation` and `static` hierarchies for defect and defect-free supercells.
- `analysis`: Derived defect-analysis files from postprocessing and thermodynamic analysis.
- `scripts`: Store all agent-created or adapted scripts and all operational files here, including agent-generated logs, lock files, and status files. Keep these files out of calculation folders; scientific result JSON files may be stored in the `analysis` folder.
- `backup`: Selected calculation files and metadata as specified in [Data backup](../data-backup/SKILL.md).

Keep all generated files and folders within the calculation root. Run each calculation only in its prescribed working directory, keep loose agent-generated files out of the root, and avoid duplicate or unnecessary files.

## Execution and completion

**Execution settings.** Before each stage, verify that the planned actions follow the applicable prompts and confirmed user choices. In every `INCAR`, including for continuations and in-place restarts, specify electronic initialization from scratch (`ISTART = 0` and `ICHARG = 2`). Maintain consistent `INCAR` settings across stages, changing only the settings explicitly specified for each stage. Obtain explicit user approval before using a custom replacement for a required package. Never duplicate active calculations, overwrite active files, or bypass worker locks.

**Relaxation settings.** For every structural relaxation, including continuations, use the conjugate-gradient algorithm (`IBRION = 2`) with a force convergence criterion of 0.01 eV/Å (`EDIFFG = -0.01`). Allow up to 200 ionic steps per run (`NSW = 200`).

**Output settings.** For every structural relaxation, including continuations, suppress wavefunction output (`LWAVE = False`) and charge-density output (`LCHARG = False`). For the bulk DOS calculation, output orbital projections (`LORBIT = 11`). For the defect and defect-free supercell static calculations, output the wavefunctions (`LWAVE = True`), charge density (`LCHARG = True`), and orbital projections (`LORBIT = 11`).

**Pre-submission checks.** Before every VASP job, including continuations and restarts, check the job's working directory against the path prescribed for that calculation, including all parent directory names below the calculation root. Confirm that `INCAR`, `POSCAR`, `KPOINTS`, and `POTCAR` are present and readable. Check the inputs without modifying them. Verify the structure and atom counts, species ordering, pseudopotential valences and `NELECT`, charge states, number of magnetic moments, functional parameters, cutoff energy, *k*-point mesh, convergence criteria, and relaxation or static settings, as applicable. Check the submission script against the computing environment and resources. Correct mismatches and revalidate before submitting. Before submitting a relaxation restart from scratch, verify the archive described below and confirm that the job will run in the original directory for that relaxation stage.

**Submission and monitoring.** Submit and monitor jobs within agreed limits. Record job identifiers, paths, and status. Report validation concisely without creating unnecessary files. Diagnose the stopping reason before continuing or restarting an interrupted calculation.

**Completion criteria.** Declare a relaxation complete only after verifying electronic and ionic convergence, a maximum force no greater than 0.01 eV/Å, and normal termination. Declare a static calculation complete only if it converged electronically and terminated normally.

## Continuations and restarts

**Continuation of relaxations.** For an interruption such as wall-time expiry, or when VASP directs the user to copy `CONTCAR` to `POSCAR`, first check for the numerical or structural failures listed below. If none applies, validate the saved `CONTCAR` (composition, atom count, cell volume, and geometry) and preserve the existing outputs before continuing. Create `continue_n` directories only as needed, directly under the original relaxation directory and numbered consecutively from 1. For example, the first two continuations of `relax_2` are `relax_2/continue_1` and `relax_2/continue_2`. As another example, if a neutral defect relaxation needs a continuation, place the first one in `charge_0/continue_1`. Copy the interrupted run's inputs to the new continuation directory, replacing only `POSCAR` with the latest validated `CONTCAR` from that run.

**Restart of relaxations from scratch.** Restart from scratch only for non-finite energies or forces, numerical solver failures, or an unreadable saved structure. Large atomic displacements or symmetry breaking alone are not evidence of failure. Record the diagnostic evidence and the planned recovery. Run the restart in the prescribed original directory for that relaxation, even if a continuation failed. Flag any alternate directory planned or used for this restart as a hierarchy violation, regardless of its name or location.

Identify the original attempt, its continuations, and any alternate directory already used for the restart. Confirm that all processes using files from these attempts have stopped. For each restart, create one archive under `scripts`. Include each attempt's available inputs, `OUTCAR`, and job standard-output and standard-error logs, preserving their paths relative to the calculation root. Verify the archived copies against their sources before clearing superseded outputs and continuation folders. Restore the `POSCAR` used for the first attempt at this relaxation stage. If the failed run used `ALGO = Normal`, change it to `ALGO = All`. Preserve all other inputs and settings.

**Restart of non-relaxation calculations.** The `continue_n` convention is reserved for structural relaxations. If a DOS, band structure, or dielectric constant calculation, or a static calculation for a defect-free or defect supercell, stops before completion, restart it in its original calculation directory. Do not create a `continue_n` or another alternate directory, and do not replace `POSCAR` with `CONTCAR`. Retain the same `POSCAR` and all other inputs and calculation settings. The only permitted setting modification is changing `ALGO` from `Normal` to `All` when needed for electronic convergence. If the calculation still fails with `ALGO = All`, report the failure to the user and await instructions without making further setting changes.

## Optional supporting files

These five files are optional references. They are also available in the [DefectSkills GitHub repository](https://github.com/zy75-prog/DefectSkills).

- [`vasp_settings.yaml`](../../optional_files/vasp_settings.yaml): Reference VASP settings for cross-checking calculation inputs.
- [`defect_postprocessing.py`](../../optional_files/defect_postprocessing.py): Reference implementation for `pydefect` corrections and defect formation energies.
- [`defect_thermodynamics.py`](../../optional_files/defect_thermodynamics.py): Reference implementation for defect and carrier concentrations and Fermi levels using `py-sc-fermi`.
- [`unitcell.yaml`](../../optional_files/unitcell.yaml): `pydefect` input template for the band-edge references and electronic and ionic dielectric tensors.
- [`standard_energies.yaml`](../../optional_files/standard_energies.yaml): `pydefect` input template for elemental reference energies, set to zero for the baseline formation energies.

Adapt the reference scripts to installed package versions and the calculation hierarchy while preserving the prescribed methods, energy conventions, and outputs. Validate the implementations before processing results. Generate study-specific `pydefect` inputs as described in [Postprocessing and defect formation energies](../postprocessing/SKILL.md).

## References

- [Kumagai et al. (2021), pydefect](https://doi.org/10.1103/PhysRevMaterials.5.123803)
- [Kavanagh et al. (2024), doped](https://doi.org/10.21105/joss.06433)
- [Ong et al. (2013), pymatgen](https://doi.org/10.1016/j.commatsci.2012.10.028)
- [Shen and Varley (2024), pymatgen-analysis-defects](https://doi.org/10.21105/joss.05941)
- [Squires et al. (2023), py-sc-fermi](https://doi.org/10.21105/joss.04962)
- [Ganose et al. (2018), sumo](https://doi.org/10.21105/joss.00717)
- [Jain et al. (2013), Materials Project](https://doi.org/10.1063/1.4812323)
- [VASP AI-use guidelines](https://vasp.at/info/post/ai-use-guide/)
