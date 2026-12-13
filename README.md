# Learning Intervention Lab 4.6: Independent Concept Verification Pilot

**Additive research pilot.** This does not replace any existing repository files or workflows.

## Install
Copy these four items into the same relative paths in your existing repository:

1. `concept_verifier_v46.py` (root)
2. `autonomous_v46.py` (root)
3. `data/v46_cases.json`
4. `tests/test_v46.py`
5. `.github/workflows/concept-verification-v46.yml`

## Run
In GitHub Actions, select **Learning Lab - Independent Concept Verification V4.6**, then run with `ai_enabled=true`. Download `concept-verification-v46-results` and inspect `records.json` and `summary.json`.

## Architecture
1. Qwen receives a verified concept and a fictional student's documented gap.
2. It generates a personalized instructional candidate.
3. An independent Python gate checks recognized conceptual relationships, including the direction of the discount-rate/present-value relationship, the market-versus-efficient quantity under a negative production externality, and whether VaR can be exceeded.
4. Rejected or uncertain candidates receive up to two more generation attempts. All attempts are retained in the audit log.
5. **Only approved concept-bank text is delivered automatically.** AI-generated prose is not certified merely because a few recognized claims are correct.
6. No routine instructor approval is required for this synthetic formative experiment. Instructor oversight can inspect the audit trail.

## Important limits
This is **not a general semantic verifier**. Its recognized-pattern checks may miss contradictory statements or flag quoted misconceptions. A `limited_pattern_pass` is not subject-matter certification. The experiment does not yet include a full student response/reassessment loop, so it is a concept-verification and autonomous instruction-delivery subcomponent, not a complete autonomous learning cycle. The five student records are synthetic, and no official grades or learning gains are claimed.

## Verification
Five automated tests cover the S04 DCF misconception, the present-value numerical relationship, uncertain claims, fail-closed fallback, and zero routine approvals. Live Qwen inference must be tested in GitHub Actions.
