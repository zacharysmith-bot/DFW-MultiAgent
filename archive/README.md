# Archive

Superseded experiment scripts, CPU-inference workflows, and early notes live here so `main` can stay readable. Git history still has every prior commit.

- `legacy/` — V4 through V9 Python experiments, the small-Qwen runners, and `dfw_agents/`. The test package (`tests/__init__.py`) adds this directory to `sys.path`. Running a script from `archive/legacy/` still finds its siblings.
- `workflows/` — GitHub Actions that ran those experiments, including CPU model downloads. They are not active workflows. The only live workflow is `.github/workflows/tests.yml`.
- `root-notes/` — earlier README and install notes.

Do not treat archived metrics as an unseen test. The 75-explanation benchmark those scripts used is now `benchmarks/regression/challenge_75.json`, and it was reused during development.
