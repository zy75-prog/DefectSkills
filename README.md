# DefectSkills

<p align="center">
  <img src="figures/defectskills_logo_interior_vacancy.png" alt="DefectSkills logo" width="420">
</p>

<div align="justify">

DefectSkills provides structured prompts for AI agents performing first-principles point-defect calculations in semiconductors and insulators using VASP. The prompts guide setup, execution, postprocessing, validation, recovery, and backup, with researcher decisions at key stages.

![Overview of the DefectSkills workflow](figures/workflow_overview.png)

This repository accompanies:

Z. Yuan, Y. Zhu, and G. Hautier, “DefectSkills: Guiding AI agents through first-principles calculations for point defects in semiconductors and insulators,” arXiv:2611.05654 (2026).

Paper: https://arxiv.org/abs/2611.05654

## Repository contents

- [Markdown skills](skills/README.md) organize the workflow by stage and include a workflow graph.
- [DefectSkills.pdf](DefectSkills.pdf) contains the complete prompts.
- [DefectSkills.tex](DefectSkills.tex) is the LaTeX source.
- [figures/](figures/) contains the workflow and researcher decision diagrams.
- [optional_files/](optional_files/) contains reference scripts and input templates.
- [scientific-validation/](scientific-validation/) contains the optional scientific validation guide.

## How to use

1. Open a new agent session, such as a Codex chat.
   - **Markdown skills.** Make this repository available to the agent and give it the [skills page](skills/README.md) as its starting point.
   - **PDF.** Attach [DefectSkills.pdf](DefectSkills.pdf).
2. Connect the agent to the authorized compute cluster and provide the absolute parent directory for the calculations.
3. Send a request like this, replacing the bracketed text.

   > I want to study [point defects or defect properties] in [material formula] using DefectSkills.

4. Answer the agent’s setup questions and confirm the calculation settings.

## Scientific validation and follow-up

Use this optional guide after postprocessing to assess result reliability and identify follow-up calculations.

- [Read the guide (PDF)](scientific-validation/scientific-validation.pdf)
- [Use the Markdown skill](skills/scientific-validation/SKILL.md)
- [Download the LaTeX source](scientific-validation/scientific-validation.tex)

## License

The natural-language prompts and original figures are licensed under CC BY 4.0, while the files in `optional_files/` are licensed under the MIT License. `DefectSkills.pdf` remains subject to the license stated on arXiv. See [LICENSE.md](LICENSE.md) for details and pydefect attribution.

</div>
