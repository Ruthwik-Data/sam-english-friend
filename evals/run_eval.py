#!/usr/bin/env python3
"""
Behavioral eval for Sam's repeat-after-me validator.

Scores the validator prompt as a 4-way classifier over labeled
(target, attempt) -> expected-bucket cases, and reports the two metrics that
matter most for an anxious learner:

  * false_correction_rate  -- the tutor corrects when the learner was actually
                              right (RIGHT / LIKELY_MISHEARING). This is the
                              guardrail metric; it maps 1:1 to the industry
                              failure mode of confidently-wrong feedback on
                              accented speech.
  * missed_error_rate      -- the tutor lets a real slip pass. The other side
                              of the precision/recall tradeoff.

Zero third-party dependencies (Python stdlib only).

Usage
-----
  # Validate the dataset without calling any model (runs anywhere):
  python3 run_eval.py --dry-run

  # Real run against OpenAI (Sam runs on GPT):
  export OPENAI_API_KEY=sk-...
  python3 run_eval.py --model gpt-4o-mini

Outputs results/report.md and results/raw.jsonl on a real run.
"""
import argparse
import json
import os
import sys
import urllib.request
import urllib.error
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
BUCKETS = ["RIGHT", "LIKELY_MISHEARING", "ONE_REAL_SLIP", "MOSTLY_LOST"]
NO_CORRECT = {"RIGHT", "LIKELY_MISHEARING"}   # buckets where the tutor must NOT correct


def load_dataset(path):
    cases = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as e:
                sys.exit(f"[dataset] line {i}: invalid JSON: {e}")
            for field in ("id", "target", "attempt", "expected"):
                if field not in row:
                    sys.exit(f"[dataset] line {i}: missing field '{field}'")
            if row["expected"] not in BUCKETS:
                sys.exit(f"[dataset] {row['id']}: bad expected bucket {row['expected']!r}")
            cases.append(row)
    return cases


def call_openai(system_prompt, user_msg, model, api_key):
    body = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_msg},
        ],
        "temperature": 0,
        "response_format": {"type": "json_object"},
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=body,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return payload["choices"][0]["message"]["content"]


def parse_bucket(raw):
    """Best-effort extraction of the bucket from a model's JSON reply."""
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start == -1 or end == -1:
            return None, raw
        try:
            obj = json.loads(raw[start:end + 1])
        except json.JSONDecodeError:
            return None, raw
    bucket = str(obj.get("bucket", "")).strip().upper()
    return (bucket if bucket in BUCKETS else None), obj.get("reason", "")


def score(results):
    n = len(results)
    correct = sum(1 for r in results if r["predicted"] == r["expected"])
    confusion = defaultdict(Counter)
    for r in results:
        confusion[r["expected"]][r["predicted"] or "PARSE_FAIL"] += 1

    # guardrail metric: corrected when it should NOT have
    no_correct_cases = [r for r in results if r["expected"] in NO_CORRECT]
    false_corrections = [r for r in no_correct_cases if r["predicted"] == "ONE_REAL_SLIP"]
    fcr = len(false_corrections) / len(no_correct_cases) if no_correct_cases else 0.0

    # missed real slips
    slip_cases = [r for r in results if r["expected"] == "ONE_REAL_SLIP"]
    missed = [r for r in slip_cases if r["predicted"] in NO_CORRECT]
    mer = len(missed) / len(slip_cases) if slip_cases else 0.0

    return {
        "n": n,
        "accuracy": correct / n if n else 0.0,
        "false_correction_rate": fcr,
        "missed_error_rate": mer,
        "confusion": confusion,
        "false_corrections": false_corrections,
        "missed": missed,
    }


def render_report(m, model):
    lines = []
    lines.append("# Validator eval report\n")
    lines.append(f"- Model under test: `{model}`")
    lines.append(f"- Cases: **{m['n']}**")
    lines.append(f"- Bucket accuracy: **{m['accuracy']*100:.1f}%**")
    lines.append(f"- **False-correction rate (guardrail): {m['false_correction_rate']*100:.1f}%**  "
                 "_(corrected when the learner was actually right)_")
    lines.append(f"- Missed-error rate: {m['missed_error_rate']*100:.1f}%  "
                 "_(let a real slip pass)_\n")
    lines.append("## Confusion matrix (rows = expected, cols = predicted)\n")
    header = "| expected \\ predicted | " + " | ".join(BUCKETS) + " |"
    lines.append(header)
    lines.append("|" + "---|" * (len(BUCKETS) + 1))
    for exp in BUCKETS:
        row = m["confusion"].get(exp, Counter())
        cells = " | ".join(str(row.get(b, 0)) for b in BUCKETS)
        lines.append(f"| **{exp}** | {cells} |")
    if m["false_corrections"]:
        lines.append("\n## False corrections (the ones that hurt trust)\n")
        for r in m["false_corrections"]:
            lines.append(f"- `{r['id']}` expected **{r['expected']}**, got **ONE_REAL_SLIP** — "
                         f"target: \"{r['target']}\" / attempt: \"{r['attempt']}\"")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", default=os.path.join(HERE, "dataset.jsonl"))
    ap.add_argument("--prompt", default=os.path.join(HERE, "classifier_prompt.txt"))
    ap.add_argument("--model", default=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"))
    ap.add_argument("--limit", type=int, default=0, help="cap number of cases (0 = all)")
    ap.add_argument("--dry-run", action="store_true", help="validate dataset only; no API calls")
    ap.add_argument("--out", default=os.path.join(HERE, "results"))
    args = ap.parse_args()

    cases = load_dataset(args.dataset)
    if args.limit:
        cases = cases[:args.limit]

    dist = Counter(c["expected"] for c in cases)
    print(f"Loaded {len(cases)} cases. Distribution: "
          + ", ".join(f"{b}={dist.get(b,0)}" for b in BUCKETS))

    if args.dry_run:
        print("Dataset is well-formed. (dry run — no model was called)")
        return

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        sys.exit("OPENAI_API_KEY not set. Export it, or use --dry-run to validate the dataset.")

    with open(args.prompt, encoding="utf-8") as f:
        system_prompt = f.read()

    results = []
    for c in cases:
        user_msg = f"TARGET: {c['target']}\nATTEMPT: {c['attempt']}"
        try:
            raw = call_openai(system_prompt, user_msg, args.model, api_key)
            predicted, reason = parse_bucket(raw)
        except urllib.error.HTTPError as e:
            sys.exit(f"[api] {c['id']}: HTTP {e.code}: {e.read().decode('utf-8', 'ignore')[:300]}")
        mark = "ok " if predicted == c["expected"] else "MISS"
        print(f"  {mark} {c['id']}: exp {c['expected']:<17} got {predicted}")
        results.append({**c, "predicted": predicted, "model_reason": reason})

    m = score(results)
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "raw.jsonl"), "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    report = render_report(m, args.model)
    with open(os.path.join(args.out, "report.md"), "w", encoding="utf-8") as f:
        f.write(report)

    print("\n" + report)
    print(f"Wrote {args.out}/report.md and {args.out}/raw.jsonl")


if __name__ == "__main__":
    main()
