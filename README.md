# DFW evidence-grounded multi-agent quality update (v3)

This is a **patch** for the existing `DFW-MultiAgent` GitHub repository, not a replacement of the entire repository. Preserve your `cli.py`, `assignment/`, `submissions/`, `requirements.txt`, and existing tests.

## Install
1. Replace `dfw_agents/core.py` with the included file.
2. Add `tests/test_quality_gates.py` to your existing tests folder.
3. Keep your current `.github/workflows/run-local-model.yml` (the update includes a copy for convenience, with the 1.5B model).
4. Commit to `main`. In Actions, select **DFW AI - No API Key**, choose `S01`, run, then download `dfw-feedback-S01`.

## What changes
- Deterministic preflight audit identifies observable gaps in problem framing, README opening instructions, and documented human checking of AI work.
- The LLM must provide **nonempty evidence for all three criteria**. An empty evidence object now triggers an instructor-review status, not downstream hallucination.
- Gap selection is restricted to objectively flagged criteria; the LLM explains a *hypothesis* rather than declaring a student's misconception.
- Instruction is explicitly targeted to the selected competency and a different worked example.
- Reassessment rejects obvious generic questions and very short prompts.
- Failed quality gates return a structured `instructor_review_*` result, so the workflow can complete and export diagnostics instead of presenting fabricated learning progress.
- Existing model JSON validation and retries are preserved.

## Important boundaries
The audit is a heuristic, not an authoritative rubric grader. The content gates check structure and minimal detail, not pedagogical validity. A weak 1.5B model may still produce misleading but formally valid text. Review the generated evidence and instruction manually before student use. No student mastery or learning improvement is claimed. The GitHub Actions runner is temporary; reassessment responses require a persistent stateful environment. Use only fictional student data in a public repository.

## Expected output
Successful generation: `status: awaiting_response`. If a quality gate rejects the content: `status: instructor_review_assessment_quality_failure`, `instructor_review_diagnosis_quality_failure`, `instructor_review_instruction_quality_failure`, or `instructor_review_reassessment_quality_failure`.
