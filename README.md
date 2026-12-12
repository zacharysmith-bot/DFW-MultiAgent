# DFW Reassessment Pilot: Student answers + 20 synthetic tests

A small **add-on** to the existing `DFW-MultiAgent` GitHub repository. It does not replace the working v5 agents or modify `dfw_agents/core.py`.

## Student experience
The static page at `docs/index.html` lets a fictional student choose an ID and competency, read an approved transfer question, write an answer, and **download an answer JSON file**. It is not an authenticated online submission and does not store or transmit the answer. For a real course, use an institution-approved LMS submission system instead.

## Instructor's simple GitHub test
1. Add `reassessment.py`, `hypothetical_responses.csv`, `tests/test_reassessment.py`, `docs/index.html`, and `.github/workflows/reassess.yml` to the existing repo, preserving their paths. Do not delete existing code or submissions.
2. Commit to `main`.
3. Open **Actions > DFW Reassessment - No API Key > Run workflow**.
4. Select `synthetic_20` to evaluate all 20 fictional answers. Or select `student_S01` and paste a fictional answer into the input field.
5. Open the completed run and download `dfw-reassessment-results` under **Artifacts**. Review `reassessment_results.csv`, `reassessment_results.json`, and `summary.json`.
6. Optional: publish `/docs` with GitHub Pages to display the practice answer form. This does not create an authenticated submission service.

## Design decisions
- No API key, paid model, persistent server, or GitHub secret required.
- The 20 fictional answers include strong, partial, and weak demonstrations across three competencies.
- Deterministic provisional 0/2/4 practice scoring gives reproducible evidence for pipeline testing. **This is not AI-generated scoring**. It intentionally separates testing the submission workflow from validating model-based evaluation.
- The existing v5 Qwen agent can still be used for independent feedback and instructor review in a persistent environment. This add-on does not claim to invoke it in GitHub Actions.
- `hypothetical_responses.csv` is synthetic. It does not establish that any student learned after feedback, nor is it a pre/post experiment.
- The approved question bank has one transfer item per competency. Real mastery assessment requires additional unseen equivalent questions and validation against human scoring.

## File locations
`reassessment.py`: Python scoring and result export. `hypothetical_responses.csv`: 20 fabricated student responses. `docs/index.html`: static response form. `.github/workflows/reassess.yml`: GitHub cloud execution. `tests/test_reassessment.py`: unit tests.
