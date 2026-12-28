# 01 — Repository Audit and Implementation Plan

Act as a staff engineer doing a pre-build audit. Do not make broad code changes in this task.

1. Inspect the monorepo and read `AGENTS.md` plus the relevant architecture/spec documents.
2. Run existing Python tests if possible. Check whether the CLI validation and synthetic demo commands run.
3. Inspect the current FastAPI and Next.js scaffolds. Identify build/type/lint issues without masking them.
4. Check the particle-globe implementation's topology and geometry assumptions. Verify that the chosen `world-atlas` asset path exists in the installed package and that its licence is recorded.
5. Produce a table: requirement, existing implementation, missing work, test/evidence, priority.
6. Produce a file-by-file phased plan with P0/P1/P2 scope.
7. Identify any spec/code inconsistencies, especially around dividends, share adjustment basis, position risk, costs, and holdout slicing.

Do not add real data, tune thresholds, add dependencies or change strategy parameters in this audit. Do not claim a test passed unless executed. End with the exact next prompt to run.
