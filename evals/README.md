# Behavioral eval — the validator

Sam's hardest behavior is the **repeat-after-me check**: given a target sentence and a
transcript of what the learner said, decide whether to praise, ignore a likely
mis-hearing, correct one real slip, or gently re-say. This is exactly where AI speaking
apps fail — they "correct" accented speech the learner produced perfectly — so it's the
behavior most worth evaluating.

This folder treats that behavior as a **4-way classifier** and scores it.

## What's here

| File | Role |
|------|------|
| `dataset.jsonl` | 29 labeled `(target, attempt) -> expected bucket` cases, each with a rationale |
| `classifier_prompt.txt` | The system-under-test: the validator rules as a single-turn classifier |
| `run_eval.py` | Stdlib-only harness — scores the prompt, writes a report |
| `results/` | Report + raw model outputs from a run |

## The metrics

Accuracy alone hides the thing that matters, so the harness reports two directional metrics:

- **False-correction rate (the guardrail).** Of the cases where the learner was *right*
  (`RIGHT` or `LIKELY_MISHEARING`), how often did the model choose to correct
  (`ONE_REAL_SLIP`)? This maps 1:1 to the industry failure mode — confidently-wrong
  feedback on accented speech — and it's the number I'd hold the product to. **Target: near 0%.**
- **Missed-error rate.** Of the genuine slips (`ONE_REAL_SLIP`), how often did the model
  let them pass? The other side of the tradeoff.

Plus a full confusion matrix and a list of every false correction, so failures are
inspectable, not just counted.

## The design tradeoff this measures

For an anxious learner, a false correction costs far more than a missed one — a wrong
correction on speech they got right destroys trust; a missed article error just delays a
fix. So the validator is deliberately tuned toward **precision over recall**: when a
difference could be a transcriber mishearing an accent, it does *not* correct.

The dataset makes that choice testable rather than hand-wavy:

- **Minimal pairs** isolate the boundary. `M09` ("two" heard as "to") is a homophone →
  do not correct. `S02` (missing "two") is a real content-word loss → correct. Same target
  family, opposite labels — the model has to make the distinction the whole design rests on.
- **Contested cases are labeled honestly.** `M08` (a dropped "to") is tagged `contested`:
  some ESL learners really do drop "to," but a transcript can't tell that from a
  mis-hearing, so the design rule treats it as a mis-hearing. That's a conscious
  precision-over-recall call, and the eval measures its cost (it will show up as
  missed-error rate, by design).

## Run it

No third-party packages.

```bash
# Validate the dataset (runs anywhere, no key):
python3 run_eval.py --dry-run

# Real run — Sam runs on GPT, so score against an OpenAI model:
export OPENAI_API_KEY=sk-...
python3 run_eval.py --model gpt-4o-mini        # or set OPENAI_MODEL
```

The harness prints per-case pass/fail and writes `results/report.md` (metrics + confusion
matrix + every false correction) and `results/raw.jsonl` (each model reply).

## Why this is the point, not a footnote

The buckets in `classifier_prompt.txt` are the *same* buckets the live tutor uses. The eval
rubric and the product behavior are one artifact — so a change to the prompt can be
regression-tested against this set instead of vibe-checked. Designing the behavior and
designing the test for it are the same act.

> Not yet run against a live model here (no API key in the build environment). The dataset
> and harness are complete and runnable with a key; `results/` will populate on the first run.
