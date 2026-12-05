# Player build packaging status

The standalone Windows and Linux Player installers are **not built in this source delivery**. They must be produced and tested on their target operating systems (or by a verified cross-platform CI runner) because the Student Brief requires a bundled Python runtime, bundled Node runtime, four local services, built Nuxt output, local SQLite, single-process rate limits, a first-run BYOK popup and a clean-machine install test.

Do not label a source ZIP or the Docker developer build as a Player installer.

## Packaging work remaining

1. Add a launcher that starts/stops the gateway and three game services on `127.0.0.1`, launches the bundled Nuxt production server, and opens the browser.
2. Bundle Python 3.12 plus the four service dependency sets. Bundle a supported Node 22 runtime plus `frontend/.output`.
3. Add the first-run dialog for BYOK key, Test key, optional email and app password. Save settings in the player's OS data directory, not inside the installer or repository. Use SQLite and explicitly document single-process in-memory limits.
4. Build Windows and Linux artifacts on their own runners; preserve the player's data directory across upgrades.
5. Test on clean Windows and Linux machines with no Python, Node or Docker installed.
6. Publish both installers as GitHub Release assets and record checksums.

The developer build is the runnable build in this repository: see `README.md` and `DEVELOPING.md`.
