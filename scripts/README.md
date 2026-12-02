# DefectSkills Deterministic Helpers

Agent-agnostic Python 3 standard-library CLI helpers for validating and managing VASP calculations under the DefectSkills protocol (usable in Codex, Antigravity, or standalone scripts).

## Scripts

- `build_potcar.py`: Concatenate licensed PAW datasets in `POSCAR` species order and verify byte-for-byte SHA-256 agreement.
- `presubmit_check.py`: Read-only validation of path hierarchy, `INCAR`, `POSCAR`, `KPOINTS`, `POTCAR`, `NELECT`, `MAGMOM`, and scheduler directives before submission.
- `check_vasp_run.py`: Parse `OUTCAR`, `vasprun.xml`, and `CONTCAR` for electronic/ionic convergence, max force (`<= 0.01 eV/A`), normal termination, and recovery classification.
- `manage_recovery.py`: Automate `continue_n` creation (`continue`), checksum-verified `scripts/` archiving + `ALGO = All` relaxation restarts (`restart-relax`), and in-place non-relaxation restarts (`restart-nonrelax`).
- `audit_statics.py`: Run the pre-postprocessing audit tracing `defect/static` back to converged `defect/relaxation` `CONTCAR`s and verifying `OUTCAR`/`vasprun.xml` energy agreement and bulk consistency.
