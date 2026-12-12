# DFW Learning Intervention Lab

**An experimental, evidence-grounded AI workflow for diagnosing learning gaps, delivering targeted instruction, and reassessing comprehension.**

> **Research prototype | Synthetic student data | Instructor review required**
>
> This repository demonstrates a proposed instructional intervention process. It is not a validated grading system, a production learning management system, or evidence that AI improves student outcomes.

## Why this project exists

A score can reveal that a student did not meet an expectation without explaining *which competency is missing* or *what instruction should come next*. The DFW Learning Intervention Lab explores a closed-loop alternative: align assessments with observable competencies, identify documented gaps, provide focused instructional support, and ask students to demonstrate understanding on a different task.

The central research question is:

**Can AI-generated, evidence-validated instructional feedback help students address specific learning gaps and demonstrate transferable comprehension?**

## How the learning loop works

1. **Assess observable evidence.** Deterministic Python checks inspect assignment artifacts against explicit requirements. These checks identify omissions, not the student's underlying cognitive cause.
2. **Identify a learning target.** The system selects a competency with a documented deficiency. AI may suggest a possible explanation, while preserving uncertainty.
3. **Intervene instructionally.** A local language model generates targeted feedback and examples using the verified gap and a competency-specific instructional contract.
4. **Validate the feedback.** Python checks for known contradictions, unsupported praise, irrelevant rubric commentary, and other quality concerns. Rejected feedback is retained for analysis; an approved instructional fallback is provided.
5. **Reassess independently.** A different scenario asks the student to apply the competency. Provisional rule-based checks and optional AI review can be compared, with disagreements flagged.
6. **Review and improve.** Learning records summarize observed gaps, interventions, responses, and unresolved questions for instructor consideration.

## The demonstration

The pilot uses **20 entirely fictional student records** based on a project-brief assignment requiring:

- `spec.json`: project title, problem, audience, path, and version.
- `README.md`: Purpose; How to open or run; Data; Claims; AI use; Limits.
- `ai_log.jsonl`: at least three genuine, distinct AI-use entries documenting what the student checked, changed, kept, or rejected.

Three focal competencies are tested:

| Competency | Observable evidence | Example learning gap |
| --- | --- | --- |
| Problem framing | Specific intended user and measurable constraint | Audience named, but no time, budget, or capacity limit |
| Technical communication | Reproducible opening instructions and substantive README sections | “Open the file” without a filename or first action |
| Responsible AI use | Specific AI tasks and documented human oversight | AI assistance described without verification |

The repository includes synthetic submissions, sample feedback, independent transfer questions, and simulated reassessment responses. **Any changes in scores across fabricated attempts are simulation results, not measured learning gains.**

## Architecture

| Layer | Responsibility | Implementation |
| --- | --- | --- |
| Evidence audit | Check observable assignment requirements | Deterministic Python |
| Learning-gap routing | Select documented deficiencies | Explicit competency rules |
| Instructional feedback | Explain the gap and suggest targeted practice | Local Qwen instruction model via Hugging Face Transformers |
| Feedback validation | Check basic quality and known evidence contradictions | Python quality gates plus instructor review |
| Reassessment | Present a different competency-aligned scenario | Approved question and scoring-guide bank |
| Learning records | Capture attempts, interventions, and provisional outcomes | JSON/CSV artifacts in the demonstration |
| Cloud execution | Run batch experiments without inference API keys | GitHub Actions on hosted runners |

The same local model can serve different instructional roles. The workflow is **hybrid**, not an unrestricted autonomous grading agent: deterministic evidence and approved assessment criteria constrain generative AI.

## Getting started

### Explore the code and sample data

Browse the synthetic student submissions and the assignment/rubric files. The project has evolved through several experimental versions; the latest feedback-validation workflow is **DFW V9 Evidence Consistency**. Earlier scripts are retained as research history and should not be mistaken for a single production pipeline.

### Run the feedback-validation experiment on GitHub

1. Open the repository's **Actions** tab.
2. Select **DFW V9 Evidence Consistency**.
3. Choose **Run workflow** on the `main` branch.
4. Start with `ai_enabled = true` and `cases = 3`; expand to `20` after reviewing quality and runtime.
5. Download the workflow artifact `dfw-v9-feedback-results`.
6. Inspect `feedback_records.json`, `feedback_records.csv`, and `summary.json`.

The feedback records distinguish accepted AI text, rejected AI text, approved fallback feedback, and quality-check reasons. A successful workflow run indicates successful execution, **not** that the feedback has been educationally validated.

### Run Python locally (optional)

The feedback experiment can also be run from the repository root:

```bash
python -m pip install -r requirements.txt
python v9_feedback.py --ai --limit 3 --out v9_output
```

This downloads a public instruction model and runs inference locally. Hardware, package availability, model-download access, and runtime may vary. To test the deterministic fallback without loading a model:

```bash
python v9_feedback.py --out v9_output
```

## Current evidence and limitations

In the initial **three-case Version 9 test**, two model-generated responses were rejected for contradictions with verified evidence, and one AI-literacy response was accepted by the implemented checks. This is a small engineering demonstration, not a representative accuracy estimate.

Known limitations include:

- The synthetic cases are limited and contain repeated competency patterns.
- Rule-based evidence checks may miss nuanced but valid student work.
- The small local model may generate incorrect, vague, or malformed explanations.
- Pattern-based contradiction checks cannot detect every semantic inconsistency.
- Automated acceptance is not equivalent to instructor approval.
- A single reassessment response does not demonstrate durable mastery or establish causal learning improvement.
- GitHub Actions runs batch jobs; GitHub Pages cannot host the Python model as an always-on service.
- The demonstration does not provide secure authentication, institutional data storage, or production LMS integration.

**Do not upload identifiable student submissions, grades, or protected education records to a public repository.** A real-student pilot requires institution-approved privacy, security, access, and assessment procedures.

## Evaluation roadmap

The next research phase should compare three instructional conditions:

1. Deterministic feedback only.
2. Unvalidated AI-generated feedback.
3. Evidence-validated AI-generated feedback.

Each condition should use equivalent initial assessments and independent reassessments. Outcomes of interest include feedback accuracy, actionability, comprehension, transfer, instructor-review burden, and persistence of learning over time. A controlled or appropriately matched comparison would be needed before attributing differences to AI intervention.

## Repository status

**Current stage:** Experimental Python and GitHub Actions workflows, synthetic datasets, evidence-consistency validation, and prototype reassessment logic.

**Not yet complete:** A consolidated production application, authenticated student submission service, persistent multi-session learning records, validated AI assessment, and empirical evidence of improved student outcomes.

The public-facing demonstration should present selected precomputed synthetic examples and clearly label what was produced by deterministic code, by a language model, and by instructor-authored materials.

## Project stewardship

Developed as an exploratory teaching-and-learning research project by **Zachary Smith**. The project is intended to support discussion, reproducible experimentation, and further instructional design, not to replace faculty judgment.

## License and contributions

No license is specified in this draft. Repository reuse permissions should be clarified before inviting external contributions or redistribution. Feedback on assessment alignment, instructional quality, validation methods, and research design is welcome.
