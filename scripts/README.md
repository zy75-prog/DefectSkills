# DefectSkills Deterministic Helpers

Agent-agnostic Python 3 standard-library CLI helpers for validating and managing VASP calculations under the DefectSkills protocol (usable in Codex, Antigravity, or standalone scripts).

## Scripts

- `build_potcar.py`: Concatenate licensed PAW datasets in `POSCAR` species order and verify the bytes before replacing the destination. Rebuilding preserves other calculations that share the old file. Use `--verify-only` for a read-only comparison.
- `presubmit_check.py`: Read-only validation of path hierarchy, `INCAR`, `POSCAR`, `KPOINTS`, `POTCAR`, `NELECT`, `MAGMOM`, and scheduler directives before submission.
- `check_vasp_run.py`: Parse `OUTCAR`, `vasprun.xml`, and `CONTCAR` for electronic/ionic convergence, max force (`<= 0.01 eV/A`), normal termination, and recovery classification.
- `manage_recovery.py`: Automate `continue_n` creation (`continue`), checksum-verified `scripts/` archiving + `ALGO = All` relaxation restarts (`restart-relax`), and in-place non-relaxation restarts (`restart-nonrelax`).
- `audit_statics.py`: Run the pre-postprocessing audit tracing `defect/static` back to converged `defect/relaxation` `CONTCAR`s and verifying `OUTCAR`/`vasprun.xml` energy agreement and bulk consistency.

For a pre-submission check, pass the material's calculation root, for example `python3 scripts/presubmit_check.py BaCd2P2/unitcell/relax_1 --stage unitcell_relax --calc-root BaCd2P2`. The `phase_diagram_relax` stage expects `ISIF = 3` for crystals. Add `--molecular-reference` for a fixed-cell elemental molecule (`ISIF = 2`).
