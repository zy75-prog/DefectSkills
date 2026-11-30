# DefectSkills

DefectSkills is a set of structured prompts that serves as natural-language code for LLM-based agents performing first-principles calculations of point defects in semiconductors and insulators using VASP. It translates scientific expertise into explicit workflow instructions, decision points, validation criteria, and recovery procedures for calculation setup, execution, postprocessing, analysis, and data backup.

Through human-in-the-loop decision points, researchers define the scientific objectives and material-specific requirements, while LLM-based agents execute and validate the prescribed workflow.

![Overview of the DefectSkills workflow](figures/workflow_overview.png)

This repository accompanies:

Z. Yuan, Y. Zhu, and G. Hautier, “DefectSkills: Guiding AI agents through first-principles calculations for point defects in semiconductors and insulators,” arXiv:2611.05654 (2026).

Paper: https://arxiv.org/abs/2611.05654

## Repository contents

- `DefectSkills.tex`: LaTeX source containing an introductory summary and Sections II and III of the paper.
- `DefectSkills.pdf`: Compiled version of `DefectSkills.tex`.
- `figures/`: Workflow and user-decision figures.
- `optional_files/`: Optional reference scripts and input templates.
- `validation/`: Optional scientific validation and follow-up guide (PDF and LaTeX source).
- `skills/`: Markdown skills and the workflow graph.

## How to use

Choose either format to guide the agent.

- [**PDF**](DefectSkills.pdf) — The complete DefectSkills prompts in one document.
- [**Markdown skills**](skills/README.md) — The workflow organized by stage, with a workflow graph and an optional scientific validation skill.

1. Open a new Codex chat.
2. Connect the agent to the authorized compute cluster.
3. Attach `DefectSkills.pdf` or give the agent `skills/README.md` as its starting point. Instruct it to follow the selected prompts.
4. Provide the target-material formula and absolute parent directory.
5. Supply the requested scientific inputs and make decisions at the defined human-in-the-loop decision points.

The files in `optional_files/` are optional reference scripts.

## Scientific validation and follow-up

This optional companion guides the review of point-defect results after postprocessing and helps identify cases that warrant follow-up calculations.

- [Read the protocol (PDF)](validation/defectskills_validation_section.pdf)
- [Use the Markdown skill](skills/scientific-validation/SKILL.md)
- [Download the LaTeX source](validation/defectskills_validation_section.tex)

## Supporting calculation data

The VASP calculation data used in the paper are available on Zenodo:

https://doi.org/10.5281/zenodo.23930584

## License

The natural-language prompts and original figures are licensed under CC BY 4.0, while the files in `optional_files/` are licensed under the MIT License. `DefectSkills.pdf` remains subject to the license stated on arXiv. See [LICENSE.md](LICENSE.md) for details and pydefect attribution.
