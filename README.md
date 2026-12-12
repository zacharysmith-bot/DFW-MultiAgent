# Learning Intervention Lab 2.0

A redesigned **GitHub Pages demonstration** for the existing Learning Intervention Lab / `DFW-MultiAgent` repository. This is a **presentation-layer upgrade**, not a new AI backend.

## Five views

1. **Learning Observatory:** V9 feedback-validation results, competency breakdown, and illustrative classroom map.
2. **Student Journey:** Five-stage fictional trajectory plus a separately labeled actual V9 model-output record.
3. **Instructor Intelligence:** Filterable V9 evidence table, rejection reasons, and instructional review prompts.
4. **Experience the Lab:** Browser-only practice and independent transfer tasks with transparent deterministic checks. No live AI or data submission.
5. **Research & Methods:** Evidence provenance, research boundaries, and evaluation roadmap.

## Publish on your existing site

Replace the contents of the repository's `docs/` directory with the contents of this release's `docs/` directory. **Preserve the folder structure**, including `docs/data/` and all JSON files. Commit to `main`. If GitHub Pages is already configured to publish `main` from `/docs`, the website will update automatically after deployment. You do not need a new repository, GitHub workflow, API key, or paid service.

**Do not replace or delete the existing Python agents, workflows, submissions, or root README unless you choose to update the project description separately.**

## Data provenance

- `docs/data/demo_records.json`: 20 precomputed V9 Qwen feedback cases with accepted/rejected validation decisions (8 accepted, 12 rejected). These are the actual prior synthetic experiment outputs.
- `docs/data/illustrative_journeys.json`: 20 **manually constructed** fictional intervention pathways and scores. These are UI examples, not measured learning outcomes or the V9 run.
- `docs/data/diverse_synthetic_cases.json`: 20 varied fictional project statements for a future model experiment. They are not shown as evaluated model outputs.

No personal information is submitted or stored. Practice responses exist only in the browser's current session. The dashboard is static, precomputed, and not a live student learning platform.

## Testing

Run `python -m unittest discover -s tests -v` from this package's root. Serve `docs/` with a local HTTP server for browser testing, or publish with GitHub Pages. Opening `index.html` directly from disk may prevent JSON loading because browsers restrict `file://` fetches.

## Next research phase

Run the diverse synthetic cases through the actual model, obtain independent instructor ratings of feedback accuracy and relevance, then evaluate comprehension using multiple equivalent transfer items. Do not interpret the illustrated trajectories as evidence of AI-caused learning improvement.
