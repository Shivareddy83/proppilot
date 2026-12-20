# Foundation repair — 2026-12-03

## Changes in this archive

- Registration now assigns the Owner role while the User object is transient, before flush, avoiding an implicit async relationship load.
- Authenticated-user loading explicitly eager-loads User.roles and Role.permissions before permission checks.
- Request validation errors are serialized using the supported `exc.errors()` API and omit submitted input/context values.
- The Docker image installs development dependencies and copies the test suite so pytest can run inside the API container.
- The Compose host mapping remains `8001:8000` to avoid colliding with the existing RCAA service on host port 8000.
- README host URLs now use port 8001.

## Verification status

- Python source compilation: run during archive preparation.
- ZIP integrity: run during archive preparation.
- Full pytest integration suite: **not executed in this environment** because the archive-preparation runtime does not have `aiosqlite` installed and cannot reach package indexes. Run the complete suite in the project's Docker environment before treating this repair as verified.
