# DefectSkills Markdown skills

This collection decomposes the operational prompts in Sections II and III of [DefectSkills.tex](../DefectSkills.tex) into agent skills, including the instructions shown in the [workflow overview](../figures/defect_workflow.pdf) and [user decision points](../figures/user_decisions.pdf). Start a full study with the [DefectSkills workflow graph](workflow-graph/SKILL.md), which identifies the prerequisites, parallel branches, and researcher decisions. The settings and user decisions follow the manuscript.

## DefectSkills workflow graph

This graph shows the dependencies inferred from the prompts for a full study with a chemical-potential stability region. Solid arrows show prerequisites. Dotted arrows show the extra DOS information required when the user selects hybrid optics. See [Folder hierarchy](workflow-setup/SKILL.md#folder-hierarchy) for where to run each stage.

```mermaid
flowchart TD
    setup["Workflow setup and confirmed calculation settings"]
    host["Host double relaxation and structure check"]
    phase["Competing-phase relaxations and final energies"]
    dos_inputs["Prepare host DOS inputs"]
    dos_nbands["Confirm the effective DOS NBANDS"]
    dos_result["Converged host DOS"]
    band["Band structure and band-edge decision"]
    dielectric["Electronic and ionic dielectric tensors"]
    defect["Defect input validation, relaxations, and statics"]
    formation["Pre-postprocessing audit and baseline formation energies"]
    potentials["Stability analysis, vertices, and absolute chemical potentials"]
    vertices["Vertex-specific formation energies"]
    decision{"Apply the scientific validation guide?"}
    validation["Scientific validation and follow-up"]
    thermo["Defect thermodynamics"]
    backup["Data backup"]

    setup --> host
    setup --> phase
    host --> dos_inputs
    host --> defect
    dos_inputs --> dos_result
    dos_inputs --> dielectric
    dos_result --> band
    dos_inputs -.-> dos_nbands
    dos_nbands -.-> dielectric
    band --> formation
    dielectric --> formation
    defect --> formation
    phase --> formation
    phase --> potentials
    formation --> vertices
    potentials --> vertices
    vertices --> decision
    decision -->|Yes| validation
    decision -->|No| thermo
    validation --> thermo
    thermo --> backup
```

## Skills

| Skill | Task and handoff |
| --- | --- |
| [DefectSkills workflow graph](workflow-graph/SKILL.md) | Plan or resume a study and identify which stages are ready, can run concurrently, or need a decision. |
| [Workflow setup](workflow-setup/SKILL.md) | Confirm the scope and environment. Use the shared folder, submission, convergence, and recovery rules throughout the workflow. |
| [Double relaxation](unitcell-relaxation/SKILL.md) | Relax the host primitive cell twice. Pass the final converged cell, settings, and mesh to downstream calculations. |
| [Unit-cell DOS](unitcell-dos/SKILL.md) | Calculate the hybrid dense-mesh DOS and preserve the eigenvalue-derived band edges, gap, electron count, and cell volume. |
| [Hybrid band structure](unitcell-band-structure/SKILL.md) | Compare the band edges and gap with the dense-mesh DOS calculation and obtain the user's decision before postprocessing. |
| [Dielectric constant](unitcell-dielectric/SKILL.md) | Supply the full electronic and ionic dielectric tensors and their coordinate frame. |
| [Phase diagram and chemical potentials](phase-diagram/SKILL.md) | Relax competing phases and supply the chemical-potential stability region and its vertices. |
| [Defect calculations](defect-calculations/SKILL.md) | Generate supercells and charge states, screen interstitials, and run defect and bulk relaxations and statics. |
| [Postprocessing](postprocessing/SKILL.md) | Validate the completed calculations, apply corrections, compute formation energies, and ask whether to apply the companion guide. |
| [Scientific validation and follow-up](scientific-validation/SKILL.md) | If selected, assess the reliability of the defect results and propose follow-up calculations for researcher authorization. |
| [Defect thermodynamics](defect-thermodynamics/SKILL.md) | Compute equilibrium and quenched concentrations and Fermi levels at each vertex. |
| [Data backup](data-backup/SKILL.md) | Preserve the required files, metadata, and pseudopotential specifications. |

The scientific validation skill follows the standalone [Scientific validation and follow-up guide (PDF)](../scientific-validation/scientific-validation.pdf).
