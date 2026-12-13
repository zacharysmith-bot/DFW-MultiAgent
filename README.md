# Learning Intervention Lab 4.5: Personalized AI Pilot

An additive, isolated experiment. **No existing repository files are overwritten.**

## Add these three files
- `personalized_ai_v45.py` to the repository root
- `tests/test_v45.py`
- `.github/workflows/personalized-ai-v45.yml`

Reuses existing `ai_autonomy_v44.py`, `autonomous_controller_v44.py`, `data/autonomous_students.json`, and `requirements.txt`.

## What it tests
Qwen receives the fictional student's documented gap, previous answer, intervention history, and a different instructional strategy for each attempt: conceptual explanation, worked example, and transfer contrast. The controller autonomously records AI candidates, attempts bounded correction of known contradictions, delivers approved concept-bank instruction, evaluates synthetic reassessment responses, and escalates repeated failure.

**AI candidates are still not delivered.** Current pattern-based checks cannot certify the accuracy of novel explanations. All AI text and decisions are preserved for oversight. This is a necessary limitation, not a claim that autonomous AI instruction has been validated.

## Run
GitHub **Actions → Learning Lab - Personalized AI V4.5 → Run workflow**, initially with `ai_enabled=false` to check orchestration, then `true` to execute Qwen. Download `personalized-ai-v45-results` and inspect `personalized_records.json` and `summary.json`.

## Next validation gate
To permit direct AI instruction, develop independently labeled subject-matter tests and a validator that checks *all material claims*, not just known phrases. Add secure persistent student records before any real-student deployment. The current results remain synthetic and formative, not official grades or evidence of learning gains.
