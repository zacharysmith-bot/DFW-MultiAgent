# Free-AI run official-run1

Status: complete

Labels: approved

Approved by Zachary Smith on 2026-12-13.

Prompt version: v3

Level 0 may leave evidence_quote empty when that element is absent. Quote validity on levels 2 and 4 is reported separately and still requires a verbatim span. Feedback checks the evidence_quote field against the student text. The delivered message is prefixed with that verified span when the model did not paste it. Fabricated evidence, answer leaks, invented requirements, ungrounded accusations (guarantee, no risk, everyone, no limit, figure it out, refusing to open the file), and attributions the student did not write are rejected. Questions and generic teaching words are not treated as new requirements. Normalization of quotes, case, whitespace, and punctuation is reported and is used only to find a real student span. direction_contradiction rejects a message that asserts the opposite of a concept's correct_direction, including more or less negative, magnitude, absolute value, and closer to zero when the concept states the cash-flow sign. already_satisfied rejects an ask aimed at a criterion whose authored gold level is already 4, including a paraphrase. A declarative claim is not rejected here, and a settled correct_direction is left to the direction check. It does not run without that authored level. A shortened student quote ends on a word or sentence boundary, and any ellipsis sits outside the verified span.

## Conditions

```json
[
  {
    "name": "llama3.1-8b",
    "model": "llama3.1:8b",
    "temperature": 0.0,
    "num_ctx": 8192,
    "max_tokens": 1024,
    "thinking": null,
    "structured": true,
    "samples": 1,
    "consistency": "majority",
    "api": "ollama",
    "transport": "ollama",
    "timeout": 180.0,
    "truncation_fallback": "thinking_off",
    "num_ctx_honored": true
  },
  {
    "name": "qwen3.5-9b-off",
    "model": "qwen3.5:9b",
    "temperature": 0.0,
    "num_ctx": 8192,
    "max_tokens": 1024,
    "thinking": false,
    "structured": true,
    "samples": 1,
    "consistency": "majority",
    "api": "ollama",
    "transport": "ollama",
    "timeout": 180.0,
    "truncation_fallback": "none",
    "num_ctx_honored": true
  },
  {
    "name": "gemma4-12b-off",
    "model": "gemma4:12b",
    "temperature": 0.0,
    "num_ctx": 8192,
    "max_tokens": 1024,
    "thinking": false,
    "structured": true,
    "samples": 1,
    "consistency": "majority",
    "api": "ollama",
    "transport": "ollama",
    "timeout": 180.0,
    "truncation_fallback": "none",
    "num_ctx_honored": true
  }
]
```

## Call plan

```json
{
  "models": [
    "llama3.1:8b",
    "qwen3.5:9b",
    "gemma4:12b"
  ],
  "suites": [
    "feedback",
    "loop",
    "scoring",
    "verification"
  ],
  "limit": null,
  "seed": 7,
  "sampling": "full",
  "per_model": {
    "scoring": 40,
    "feedback": 40,
    "verification": 60,
    "loop": 56
  },
  "per_condition": [
    {
      "name": "llama3.1-8b",
      "model": "llama3.1:8b",
      "samples": 1,
      "calls": 196
    },
    {
      "name": "qwen3.5-9b-off",
      "model": "qwen3.5:9b",
      "samples": 1,
      "calls": 196
    },
    {
      "name": "gemma4-12b-off",
      "model": "gemma4:12b",
      "samples": 1,
      "calls": 196
    }
  ],
  "model_calls_each": 196,
  "model_calls_total": 588,
  "baseline_model_calls": 0,
  "ensemble_extra_calls": 0,
  "note": "Scoring and feedback are one call per response. Verification is one call per explanation, times samples when a condition asks for self-consistency. A positive limit is a seeded stratified sample, not the first rows: explanations cover correct, incorrect, and ambiguous, responses cover rubric levels 0, 2, and 4, and students cover weak, partial, strong, and stuck. The loop scores each authored attempt and asks for feedback only when the authored gold level is not yet 4 and another authored attempt exists. The ensemble reuses verification calls. The deterministic baseline makes no model calls. Truncation fallback and JSON repair are extra calls and are not in this count. num_ctx is sent to Ollama native /api/chat. The OpenAI-compatible route ignores it.",
  "conditions": [
    {
      "name": "llama3.1-8b",
      "model": "llama3.1:8b",
      "temperature": 0.0,
      "num_ctx": 8192,
      "max_tokens": 1024,
      "thinking": null,
      "structured": true,
      "samples": 1,
      "consistency": "majority",
      "api": "ollama",
      "transport": "ollama",
      "timeout": 180.0,
      "truncation_fallback": "thinking_off",
      "num_ctx_honored": true
    },
    {
      "name": "qwen3.5-9b-off",
      "model": "qwen3.5:9b",
      "temperature": 0.0,
      "num_ctx": 8192,
      "max_tokens": 1024,
      "thinking": false,
      "structured": true,
      "samples": 1,
      "consistency": "majority",
      "api": "ollama",
      "transport": "ollama",
      "timeout": 180.0,
      "truncation_fallback": "none",
      "num_ctx_honored": true
    },
    {
      "name": "gemma4-12b-off",
      "model": "gemma4:12b",
      "temperature": 0.0,
      "num_ctx": 8192,
      "max_tokens": 1024,
      "thinking": false,
      "structured": true,
      "samples": 1,
      "consistency": "majority",
      "api": "ollama",
      "transport": "ollama",
      "timeout": 180.0,
      "truncation_fallback": "none",
      "num_ctx_honored": true
    }
  ],
  "prompt_version": "v3"
}
```

## Scoring

| model | condition | n | exact_agreement | within_one_agreement | quadratic_weighted_kappa | quote_validity | quote_validity_level_gt0 | json_validity | truncation_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| baseline | baseline | 40 | 0.2 | 1.0 | 0.0 | 1.0 | 1.0 | 1.0 | 0.0 |
| llama3.1:8b | llama3.1-8b | 40 | 0.775 | 0.9667 | 0.7957 | 0.9833 | 0.988 | 1.0 | 0.0 |
| qwen3.5:9b | qwen3.5-9b-off | 40 | 0.8333 | 1.0 | 0.8979 | 1.0 | 1.0 | 1.0 | 0.0 |
| gemma4:12b | gemma4-12b-off | 40 | 0.9333 | 1.0 | 0.9558 | 1.0 | 1.0 | 1.0 | 0.0 |

## Feedback selection

| model | condition | n | valid_output_rate | fallback_rate | quote_inserted_rate | truncation_rate |
| --- | --- | --- | --- | --- | --- | --- |
| baseline | baseline | 40 | 1.0 | 0.0 | 0.0 | 0.0 |
| llama3.1:8b | llama3.1-8b | 40 | 0.45 | 0.55 | 0.425 | 0.0 |
| qwen3.5:9b | qwen3.5-9b-off | 40 | 0.675 | 0.325 | 0.675 | 0.0 |
| gemma4:12b | gemma4-12b-off | 40 | 0.8 | 0.2 | 0.8 | 0.0 |

llama3.1-8b rejections: already_satisfied 8, concept_not_evidenced 6, evidence_not_in_response 8
qwen3.5-9b-off rejections: already_satisfied 7, concept_not_evidenced 6
gemma4-12b-off rejections: already_satisfied 4, concept_not_evidenced 2, direction_contradiction 1, unsupported_requirement 1

Quote validity counts an empty level-0 quote as absent evidence. quote_validity_level_gt0 is exact quotes on levels 2 and 4 only. JSON validity ignores unrecovered truncation, which is its own rate.

## Explanation verification

| model | condition | n | false_accept_rate | abstention_rate | recall_correct | json_validity | truncation_rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline | baseline | 60 | 0.0 | 1.0 | 0.0 | 1.0 | 0.0 |
| llama3.1:8b | llama3.1-8b | 60 | 0.1667 | 0.0 | 0.9167 | 1.0 | 0.0 |
| qwen3.5:9b | qwen3.5-9b-off | 60 | 0.0 | 0.0 | 0.9167 | 1.0 | 0.0 |
| gemma4:12b | gemma4-12b-off | 60 | 0.0417 | 0.0 | 1.0 | 1.0 | 0.0 |
| ensemble:llama3.1-8b+qwen3.5-9b-off+gemma4-12b-off | ensemble | 60 | 0.0 | 0.15 | 0.8333 |  |  |

## Simulated loop

| model | n | mastery_rate | mean_attempts_to_mastery | escalations | invalid_feedback_reached | feedback_fallback_rate |
| --- | --- | --- | --- | --- | --- | --- |
| baseline | 16 | 0.75 | 2.0 | 4 | 0 | 0.0 |
| llama3.1:8b | 16 | 0.75 | 2.0 | 4 | 0 | 0.35 |
| qwen3.5:9b | 16 | 0.75 | 2.0 | 4 | 0 | 0.35 |
| gemma4:12b | 16 | 0.75 | 2.0 | 4 | 0 | 0.05 |

Mastery is the scripted student's progress after safe instruction, not a learning gain. Invalid model text is replaced before it would reach the student.

## Latency

| model | calls | mean_ms | p50_ms |
| --- | --- | --- | --- |
| baseline | 0 |  |  |
| llama3.1:8b | 196 | 2682 | 2553 |
| qwen3.5:9b | 196 | 3047 | 2816 |
| gemma4:12b | 196 | 2757 | 2632 |

Ensemble rule: Accept correct only when at least 2 judges say correct and none say incorrect.
