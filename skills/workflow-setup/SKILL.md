---
name: workflow-setup
description: "Set up a DefectSkills study and apply its shared VASP preflight, convergence, continuation, and restart rules."
---

# DefectSkills workflow setup

Use this skill before starting a DefectSkills study. Apply the execution, completion, and recovery rules to every calculation stage.

## Research scope and environment

[User decision points (Figure 2)](../../figures/user_decisions.pdf)

**User interaction.** Present questions one at a time using an interactive question window when available, with suggested choices and an option for a custom response.

**Environment and prerequisites.** Ask the user for the computing cluster, Python virtual environment, VASP executable and launch command, scheduler submission script, and absolute parent directory under which the target-material-specific calculation root will be created.

Verify environment activation and the availability of `pydefect`, `doped`, `pymatgen`, `pymatgen-analysis-defects`, `py-sc-fermi`, `sumo`, and `mp-api`. Modifying any existing Python environment, including installing, upgrading, downgrading, or removing packages, is strictly forbidden without explicit user approval. If no suitable environment exists, ask whether to create a Python virtual environment named `defectskills` in a user-specified directory and install these packages in it.

Confirm that VASP is accessible and the launch command is compatible with the installed build. Check that the submission script specifies the allocation account, queue or partition, CPU or GPU resources, nodes, tasks, and wall-time limit, and complies with cluster resource policies.

Confirm the path to the licensed pseudopotential library and verify that the required datasets are available. Construct the POTCAR file by direct concatenation of the original library datasets in POSCAR species order, preserving their bytes exactly. Do not parse and rewrite datasets, trim whitespace, or insert separators or extra newlines. Verify byte-for-byte agreement with the direct library concatenation before submission. Altering pseudopotential dataset contents is strictly forbidden throughout the workflow. Any access by LLMs to VASP source code or pseudopotential datasets must comply with VASP licensing and AI-use guidelines.

**Target material and research scope.** Ask the user to specify the material's chemical formula and an available identifier (e.g., Materials Project ID). Obtain its unit-cell structure from a supplied CIF or POSCAR file or a materials database, and confirm the crystal phase with the user. Ask whether to study intrinsic defects, dopants, or both. Generate vacancies, antisites, and interstitials when requested, and ask for dopant species when applicable. For each dopant, ask whether to consider substitutional sites, interstitial sites, or both. For simplicity, this computational protocol focuses on semiconductors and insulators without magnetic elements and neglects spin–orbit coupling (SOC). Users may extend it to magnetic materials or include SOC by specifying the corresponding settings and workflow modifications.

## Folder hierarchy

Create the calculation root directly under the absolute parent directory specified by the user. Name it with the plain-text formula of the target material (for example, `BaCd2P2`) and report its absolute path. If the directory already exists and is nonempty, obtain explicit user approval before modifying or reusing it. Create the following folders as siblings directly under the calculation root, as needed.

- `unitcell`: Unit-cell structural relaxations in `relax_1` and `relax_2` subfolders.
- `dielectric`: Electronic and ionic contributions to the dielectric tensor for use in charged-defect corrections.
- `dos`: Unit-cell electronic density of states (DOS) for defect thermodynamics.
- `band`: Unit-cell band structure along high-symmetry paths.
- `phase_diagram`: Competing-phase calculations and chemical-potential stability analysis.
- `defect`: Matching `relaxation` and `static` hierarchies for defect-free supercell and defect calculations.
- `analysis`: Derived defect-analysis files from postprocessing and thermodynamic analysis.
- `scripts`: Store all agent-created or adapted scripts and all operational files here, including logs, lock files, and status files. Keep these files out of calculation folders; scientific result JSON files may be stored in the `analysis` folder.
- `backup`: Back up the VASP inputs and outputs, `defect_metadata.json`, and `POTCAR.specs` specified in the data-backup step, excluding POTCAR files and preserving the calculation folder hierarchy.

Run every calculation in its prescribed subfolder. Keep all generated files and directories within the calculation root and place each file in its designated folder. Keep the calculation root free of loose agent-generated files and avoid duplicate versions and unnecessary files.

## Execution and completion

**Execution settings.** Before each workflow stage, review the instructions for that stage, any relevant guidance elsewhere in the prompts, and the confirmed user choices. Verify that the planned actions follow those instructions and choices. In every INCAR, including those used for relaxation continuations and in-place retries, specify electronic initialization from scratch (`ISTART = 0` and `ICHARG = 2`). Maintain consistent INCAR settings across calculation stages, changing only the settings explicitly specified for each stage. Using custom replacements for required packages is strictly forbidden without explicit user approval. Never duplicate active calculations, overwrite active files, or bypass worker locks.

**Relaxation settings.** For every structural relaxation, including continuations, use the conjugate-gradient algorithm (`IBRION = 2`) with a force convergence criterion of 0.01 eV/Å (`EDIFFG = -0.01`). Allow up to 200 ionic steps per run (`NSW = 200`).

**Output settings.** For every structural relaxation, including continuations, suppress wavefunction output (`LWAVE = False`) and charge-density output (`LCHARG = False`). For the bulk DOS calculation, output orbital projections (`LORBIT = 11`). For the defect and defect-free supercell static calculations, output the wavefunctions (`LWAVE = True`), charge density (`LCHARG = True`), and orbital projections (`LORBIT = 11`).

**Completion criteria.** Declare a relaxation complete only after verifying electronic and ionic convergence, a maximum force no greater than 0.01 eV/Å, and normal termination. Declare a static calculation complete only after verifying electronic convergence and normal termination.

**Pre-submission checks.** Before submitting any VASP job, including a continuation or retry, verify that its working directory matches the prescribed names and nesting. Confirm that `INCAR`, `POSCAR`, `POTCAR`, and `KPOINTS` are present and readable there. Check the inputs without modifying them. Verify the structure and atom counts, species ordering, pseudopotential valence counts and `NELECT`, charge-state selection, magnetic-moment count, functional parameters, plane-wave cutoff energy, *k*-point mesh, convergence criteria, and relaxation or static settings. Check the submission script against the environment and resources. Correct mismatches and revalidate before submission. Submit and monitor within agreed limits. Verify convergence and record job identifiers, paths, and status. Report validation concisely without unnecessary files. Follow [Continuations and restarts](#continuations-and-restarts) for interrupted runs.

## Continuations and restarts

**Continuation of relaxations.**
Diagnose the stopping reason before restarting.
Wall-time expiry, recoverable interruptions, and explicit VASP instructions to copy CONTCAR to POSCAR are treated as normal continuations. Validate the saved structure's composition, atom count, volume, and geometry, preserve existing outputs, and continue in a fresh `continue_n` directory. Create every `continue_n` as a direct subdirectory of the original relaxation directory. Number continuations consecutively from 1 within each relaxation directory. Create continuation directories only as needed. For example, if `relax_2` needs two continuations, use `relax_2/continue_1` and `relax_2/continue_2`, in that order. As another example, if a neutral defect relaxation needs a continuation, use `charge_0/continue_1` for its first continuation. Copy the calculation inputs unchanged, replacing only POSCAR with the latest valid CONTCAR.

**Restart of relaxations from scratch.** The restart is permitted only in three cases: non-finite energies or forces, numerical solver failures, or an unreadable saved structure. Large atomic displacements or symmetry breaking alone are not evidence of failure. Before restarting from scratch, record the diagnostic evidence and recovery action. Follow the procedure below strictly and make no other changes. Restart from the original POSCAR. Confirm that all processes using the superseded files have stopped. Save a lightweight archive of the inputs, OUTCAR, and job standard-output and standard-error logs, where available, from the original attempt and its continuations. Store the archive under `scripts`, preserving the relative paths and using a separate archive for each restart. Verify the archive before clearing the old outputs and continuation folders. Reuse the original calculation directory. Do not restart from the unstable CONTCAR or create an alternate directory name. If `ALGO = Normal` was used, switch to `ALGO = All` as the only setting change. Preserve all other calculation inputs and settings.

**Restart of non-relaxation calculations.** The `continue_n` convention is reserved for structural relaxations. If a DOS, band structure, or dielectric constant calculation, or a static calculation for a defect-free or defect supercell, stops before completion, restart it in its original calculation directory. Do not create a `continue_n` or another alternate directory, and do not replace POSCAR with CONTCAR. Retain the same POSCAR and all other inputs and calculation settings. The only permitted setting modification is changing `ALGO` from `Normal` to `All` when needed for electronic convergence. If the calculation still fails with `ALGO = All`, report the failure to the user and await instructions without making further setting changes.

## Optional supporting files

These five files are optional references. They are also available in the [DefectSkills GitHub repository](https://github.com/zy75-prog/DefectSkills).

- [`vasp_settings.yaml`](../../optional_files/vasp_settings.yaml): Reference VASP settings for cross-checking calculation inputs.
- [`defect_postprocessing.py`](../../optional_files/defect_postprocessing.py): Reference implementation for `pydefect` corrections and defect formation energies.
- [`defect_thermodynamics.py`](../../optional_files/defect_thermodynamics.py): Reference implementation for defect and carrier concentrations and Fermi levels using `py-sc-fermi`.
- [`unitcell.yaml`](../../optional_files/unitcell.yaml): `pydefect` input template for the band-edge references and electronic and ionic dielectric tensors.
- [`standard_energies.yaml`](../../optional_files/standard_energies.yaml): `pydefect` input template for elemental reference energies, set to zero for the baseline formation energies.

Adapt the scripts to the installed package versions and calculation hierarchy, preserving the methods, energy conventions, and outputs prescribed in this document. Validate implementations before processing results. If the YAML templates are unavailable, generate the required `pydefect` input files as described in [Postprocessing and defect formation energies](../postprocessing/SKILL.md).

## References

- [Kumagai et al. (2021), pydefect](https://doi.org/10.1103/PhysRevMaterials.5.123803)
- [Kavanagh et al. (2024), doped](https://doi.org/10.21105/joss.06433)
- [Ong et al. (2013), pymatgen](https://doi.org/10.1016/j.commatsci.2012.10.028)
- [Shen and Varley (2024), pymatgen-analysis-defects](https://doi.org/10.21105/joss.05941)
- [Squires et al. (2023), py-sc-fermi](https://doi.org/10.21105/joss.04962)
- [Ganose et al. (2018), sumo](https://doi.org/10.21105/joss.00717)
- [Jain et al. (2013), Materials Project](https://doi.org/10.1063/1.4812323)
- [VASP AI-use guidelines](https://vasp.at/info/post/ai-use-guide/)
