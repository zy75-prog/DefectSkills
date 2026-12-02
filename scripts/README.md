# DefectSkills Deterministic Helpers

Agent-agnostic Python 3 standard-library CLI helpers for validating and managing VASP calculations under the DefectSkills protocol (usable in Codex, Antigravity, or standalone scripts).

## Scripts

- `build_potcar.py`: Concatenate licensed PAW datasets in `POSCAR` species order and verify the bytes before replacing the destination. Rebuilding preserves other calculations that share the old file. Use `--verify-only` for a read-only comparison.
- `presubmit_check.py`: Read-only validation of path hierarchy, `INCAR`, `POSCAR`, `KPOINTS`, `POTCAR`, `NELECT`, `MAGMOM`, and scheduler directives before submission.
- `check_vasp_run.py`: Parse `OUTCAR`, `vasprun.xml`, and `CONTCAR` for electronic/ionic convergence, max force (`<= 0.01 eV/A`), normal termination, and recovery classification.
- `manage_recovery.py`: Automate `continue_n` creation (`continue`), checksum-verified `scripts/` archiving + `ALGO = All` relaxation restarts (`restart-relax`), and in-place non-relaxation restarts (`restart-nonrelax`).
- `audit_statics.py`: Run the pre-postprocessing audit tracing `defect/static` back to converged `defect/relaxation` `CONTCAR`s and verifying `OUTCAR`/`vasprun.xml` energy agreement and bulk consistency.

For a pre-submission check, pass the material's calculation root, for example `python3 scripts/presubmit_check.py BaCd2P2/unitcell/relax_1 --stage unitcell_relax --calc-root BaCd2P2`. The `phase_diagram_relax` stage expects `ISIF = 3` for crystals. Add `--molecular-reference` for a fixed-cell elemental molecule (`ISIF = 2`).

Build each calculation's `POTCAR` outside the source library. Each mapped dataset must identify the corresponding `POSCAR` element in its `TITEL` header. A mapping such as `Ba=Ba_sv` selects a variant for the same element.

The DOS grid must double each dimension of the final unit-cell relaxation mesh. The band and dielectric checks compare their integration points with the DOS mesh. For a symmetry-reduced band calculation, keep the DOS `IBZKPT` if the DOS `KPOINTS` uses an automatic mesh. Pass `--band-path-reference` with an independently generated explicit sumo/SeeK-path file to verify the order of the zero-weight band points.

For an O₂ molecular reference, use spin-polarized triplet settings. With unconstrained spin, check the final magnetic moment after relaxation.

For the hybrid electronic dielectric calculation, the checker reads the effective `NBANDS` from the DOS outputs and expects twice that count. An input-only dry run can supply the reference with `--dos-nbands`. The default optical grid is `NEDOS = 4000`. Pass `--optical-nedos` when the study uses a different grid.
