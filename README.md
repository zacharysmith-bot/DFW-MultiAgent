# Learning Intervention Lab

**An evidence-grounded AI instructional intervention research prototype.**

The Learning Intervention Lab explores how competency-aligned assessment evidence can support targeted instruction, feedback validation, and independent reassessment. The aim is to move beyond a score toward identifying what is missing, providing appropriate instruction, and collecting new evidence of comprehension.

> **Research demonstration only.** All students and submissions are fictional. The current results do not establish improved learning outcomes or validated grading accuracy. Every instructional decision requires instructor review before use with real students.

## Explore the demonstration

Open the `docs/` GitHub Pages site to inspect 20 precomputed synthetic feedback records. Select a student to compare:

1. The original assignment evidence and observed learning gap.
2. Qwen-generated instructional feedback.
3. The evidence-consistency decision and reason for rejection, when applicable.
4. The final feedback delivered by the prototype, either model-generated or an approved fallback.

The site is **read-only** and does not run an AI model, accept student submissions, or retain user data.

## Pilot assignment

The pilot's project brief asks students to submit `spec.json`, `README.md`, and `ai_log.jsonl`. The diagnostic competencies are:

| Competency | Observable requirement |
| --- | --- |
| Problem framing | A specific audience and measurable constraint |
| Technical communication | Substantive README sections, exact file/tool and first action |
| Responsible AI use | Genuine AI-assisted tasks and documented human checking, changes, or rejection |

## How the system works

**Evidence audit → Learning-gap selection → AI instructional feedback → Evidence-consistency validation → Independent reassessment → Instructor review**

Python handles observable checks and known contradiction patterns. A locally loaded Qwen instruction model generates feedback. Rejected text is retained for analysis, while an approved fallback provides a controlled alternative. Independent transfer tasks and simulated learning records are implemented in the development workflows, but are not a validated student-facing service.

## Findings to date

In the 20-case V9 synthetic experiment, the automated validator accepted 8 responses and rejected 12. This **40% acceptance rate** reflects a small, repetitive test set, one model, and a limited set of validation rules. It is **not** a general accuracy estimate. The dashboard displays these actual precomputed experimental outputs rather than invented results.

The model repeatedly introduced an unsupported missing-audience claim and unwarranted praise of vague README instructions. The current checks rejected those known patterns. Pattern matching cannot guarantee that all accepted feedback is correct.

## Diverse synthetic case bank

`data/diverse_synthetic_cases.json` provides 20 new fictional project statements with varied audiences, constraints, and deliberately missing elements. **These new cases have not yet been evaluated by Qwen.** They are preparation for a more representative future validation experiment and are not the data behind the current dashboard.

## Run and publish

### Publish the demonstration

1. Add `docs/index.html`, `docs/app.js`, and `docs/data/demo_records.json` to the existing GitHub repository.
2. In **Settings → Pages**, choose **Deploy from a branch**, branch `main`, folder `/docs`.
3. Open the GitHub Pages URL displayed in Settings. This publishes the read-only demonstration.

### Run the existing AI feedback experiment

The current experimental workflow is **DFW V9 Evidence Consistency**. In GitHub **Actions**, run it with `ai_enabled=true` and start with 3 cases before scaling to 20. Download the resulting artifact and inspect raw feedback and validation reasons. The public dashboard is based on the earlier 20-case run and does not automatically refresh from new artifacts.

## Research questions

- Can competency-aligned assessment identify actionable learning gaps reliably?
- Does AI-generated instructional feedback explain those gaps accurately and help students act on them?
- Do evidence-consistency safeguards reduce misleading instructional guidance?
- Can students demonstrate the same competency on an independent transfer task?
- How does validated AI feedback compare with deterministic feedback and unvalidated AI feedback?

Future evaluation should include independent instructor ratings, more varied submissions, matched or randomized instructional conditions, and multiple transfer items.

## Limitations and privacy

- All records are synthetic. Simulated score improvements do not show causal learning gains.
- The feedback validator uses conservative patterns, not general semantic entailment.
- The demonstration has no login, student submission backend, or persistent private student records.
- GitHub Pages cannot run the Python model; GitHub Actions executes batch jobs.
- Never commit real student submissions, grades, or protected education records to a public repository.
- Instructor review remains required for every AI-generated instructional response.

## Project stewardship

**Zachary Smith** · Exploratory teaching and learning research prototype.

No open-source license has been selected. Add a license only after deciding the intended reuse terms.

## Development history

The repository evolved through several experimental workflows. Keep the working V9 source and tests in place while sharing the new Pages demonstration. Archive older experiments in a separate branch or a clearly labeled `archive/` folder only after confirming they are no longer needed. **Do not delete working files simply to simplify the public interface.**
