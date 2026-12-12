# DFW closed-loop pilot (add-on to existing GitHub repository)

This adds a **persistent exportable learning record** for 20 fictional students, linking initial evidence, reassessment, corrective instruction, a second hypothetical response, and a review decision. It preserves your existing `dfw_agents/core.py`, `cli.py`, `reassessment.py`, `hypothetical_responses.csv`, and earlier workflows.

## Install
Copy these new files into your existing `DFW-MultiAgent` repository, preserving paths:
- `closed_loop.py` at the root
- `tests/test_closed_loop.py`
- `.github/workflows/closed-loop.yml`

Do **not** overwrite your existing v5 core, assignment files, or synthetic submissions. This add-on imports the existing `reassessment.py` and optionally `dfw_agents.core.LocalModel`.

## Run
1. Commit to `main`.
2. Open **Actions > DFW Closed-Loop Pilot > Run workflow**.
3. Leave **ai_review = false** for a fast deterministic test of 20 trajectories. Set true to ask the local Qwen model for an **additional** evidence-based review of the latest answer for each fictional student; this is CPU-heavy and may take considerable time or fail due to model output limits.
4. Download artifact `dfw-closed-loop-results`.
5. Inspect `learning_records.json`, `learning_records.csv`, and `summary.json`.

## What it proves and does not prove
- It demonstrates linkage across stages and reproducible state transitions, including targeted corrective instruction and a second response.
- The second responses are **fabricated**, deliberately designed to exercise the system. Improvement statistics are synthetic, not a measured instructional effect.
- Provisional 4/4 means only that deterministic practice checks found required signals; every record requires instructor review.
- Initial assignment evidence is read from `submissions/Sxx` using the existing v5 audit when available. A missing file is recorded as unavailable rather than invented.
- This workflow stores records in downloadable GitHub Actions artifacts, **not** a live database or authenticated student portal. An actual student-facing system needs institution-approved private storage, authentication, and multiple equivalent transfer items.
- Optional Qwen review is supplementary, not a replacement for the deterministic scoring guide, and has not been live-tested in this package.
