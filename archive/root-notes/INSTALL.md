# Install the Learning Intervention Lab presentation update

This is a **non-destructive rebrand and presentation package** for the existing `DFW-MultiAgent` repository. It does not rename the GitHub repository automatically or overwrite its Python agents.

1. Extract the ZIP.
2. Replace the root `README.md` with this package's `README.md`.
3. Add the `docs/` folder contents, preserving `docs/data/demo_records.json`.
4. Add `data/diverse_synthetic_cases.json` as a **new, unevaluated** synthetic case bank.
5. Optionally add `tests/test_release.py` to your repository's `tests/` folder.
6. Commit directly to `main`.
7. In **Settings → Pages**, publish `main` from `/docs`.
8. Open the resulting Pages link and check that the metrics show 20 cases, 8 accepted, and 12 rejected.

The existing repo can remain named `DFW-MultiAgent`; its public-facing title is now **Learning Intervention Lab**. If you later rename the repository, update any hard-coded links or workflow references accordingly.

**Do not replace** existing `dfw_agents/core.py`, `requirements.txt`, or GitHub Actions workflows. The dashboard uses real V9 precomputed synthetic results. It does not display newly generated diverse-case outcomes.
