---
name: workflow-graph
description: Plan, start, or resume a multi-stage DefectSkills study. Identify which skills to use, which jobs can run concurrently, what each stage needs, and when to wait for a researcher decision.
---

# DefectSkills workflow graph

Start a new study with [Workflow setup](../workflow-setup/SKILL.md). For an existing study, confirm its scope and calculation root and verify the outputs and decisions already recorded. Use the stage skills for scientific settings and apply the shared execution and recovery rules throughout.

Read the [workflow graph in the README](../README.md#defectskills-workflow-graph) before scheduling the stages below.

## Start and overlap stages

| Stage | When to start and what can run concurrently |
| --- | --- |
| [Double relaxation](../unitcell-relaxation/SKILL.md) | Confirm the target phase and the common cutoff, PAW datasets, and hybrid settings. Within the host calculation, start `relax_2` from the final converged `relax_1` structure. Check the final host structure before passing it downstream. |
| [Phase diagram](../phase-diagram/SKILL.md) | Once the common settings and the Materials Project cutoff are confirmed, start this branch alongside host relaxation. Each candidate's `relax_2` waits for its own converged `relax_1`. Independent candidates can run concurrently. |
| [Unit-cell DOS](../unitcell-dos/SKILL.md), [band structure](../unitcell-band-structure/SKILL.md), and [dielectric](../unitcell-dielectric/SKILL.md) | After the host structure passes its check, prepare the DOS inputs. With the DOS mesh and the user's dielectric method confirmed, the PBE DFPT job can run alongside DOS. For the separate hybrid optical job, establish the effective `NBANDS` used by DOS. The band-structure job requires the weighted mesh from the converged DOS calculation. |
| [Defect calculations](../defect-calculations/SKILL.md) | After the host structure passes its check, confirm the supercell size and charge-state choices with the user before generating defect configurations. Complete and validate the entire initial defect input hierarchy before submitting any defect job. After that check, PBE interstitial screening, the bulk reference relaxation, and the non-interstitial defect relaxations can run concurrently alongside the host electronic-structure calculations. Prepare interstitial inputs for the target hybrid functional after screening is complete. For each bulk or defect static run, wait for its own source relaxation to converge. |

## Join the branches and finish

1. **Postprocessing.** Wait for the user to accept the band edges and gap after the band-edge comparison and any further calculations they request. Use [Postprocessing](../postprocessing/SKILL.md) to audit the completed defect and bulk statics, the host references, and the phase-diagram energies before extracting formation energies. Apply absolute chemical potentials to the baseline energies once the stability vertices and any required dopant reservoir conditions are available. If no stability region exists, ask the researcher how to proceed before vertex-dependent analysis.
2. **Optional scientific validation.** At the [postprocessing handoff](../postprocessing/SKILL.md#handoff), ask whether to apply [Scientific validation and follow-up](../scientific-validation/SKILL.md). If the researcher opts in, assess result reliability and update affected results after any authorized follow-up. If they decline, proceed to thermodynamics.
3. **Thermodynamics.** Use [Defect thermodynamics](../defect-thermodynamics/SKILL.md) when the vertex-specific energies, DOS, site multiplicities, and confirmed temperatures are available.
4. **Backup.** Use [Data backup](../data-backup/SKILL.md) for the final verified calculations and metadata.

When a branch is waiting for a calculation or a researcher decision, advance other ready work within the agreed resource and submission limits. Before each submission, verify the inputs and working directory under the shared rules. Track completed, running, and blocked stages, with the output paths and the reason for each blocker.
