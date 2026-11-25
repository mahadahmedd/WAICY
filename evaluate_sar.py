"""Fresh FEVER-label comparison of B, C and D using matched retrieval.

D (selective) uses the same initial verdict as B and, only when the gate
triggers, the same review/adjudication result as C. This is a counterfactual
routing evaluation. It does not charge separately for the D review, but it
still computes C for every case to enable a fair comparison.
"""
import csv
import json
import random
import time
from pathlib import Path

from main import MODEL
from retrieval import retrieve_evidence
from selective_review import (
    parse_label, build_context, initial_verification,
    always_review, evidence_gate,
)

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SOURCE = DATA / "fever_dev.jsonl"
PILOT = DATA / "pilot_claims.csv"
OLD_HELDOUT = DATA / "heldout_claims.csv"
NEW_SAMPLE = DATA / "sar_fresh_claims.csv"
OUTPUT = DATA / "sar_results.csv"
ERRORS = DATA / "sar_errors.csv"
SEED = 20261120
PER_LABEL = 10   # 30 fresh claims; change before creating sample, not afterward
MAX_CLAIMS = 3   # after dry run, change to 30, not the sample itself

LABEL_MAP = {
    "SUPPORTS": "SUPPORTED",
    "REFUTES": "REFUTED",
    "NOT ENOUGH INFO": "NOT ENOUGH EVIDENCE",
}
FIELDS = [
    "id", "claim", "expected", "system_b", "system_c", "system_d",
    "gate_decision", "gate_reason", "initial_response", "review_response",
    "final_c_response", "sources", "evidence_text", "model", "elapsed_sec",
]


def load_csv(path):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sample_new_claims():
    if NEW_SAMPLE.exists():
        return load_csv(NEW_SAMPLE)

    excluded = {
        r["id"] for p in [PILOT, OLD_HELDOUT]
        for r in load_csv(p)
    }
    groups = {label: [] for label in LABEL_MAP.values()}
    seen = set()

    with SOURCE.open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            label = LABEL_MAP.get(row.get("label"))
            claim = str(row.get("claim", "")).strip()
            id_ = str(row.get("id", ""))
            if not label or not claim or id_ in excluded or claim in seen:
                continue
            seen.add(claim)
            groups[label].append({"id": id_, "claim": claim, "expected": label})

    rng = random.Random(SEED)
    sample = []
    for label, group in groups.items():
        rng.shuffle(group)
        if len(group) < PER_LABEL:
            raise RuntimeError(f"Not enough unused examples for {label}")
        sample.extend(group[:PER_LABEL])
    rng.shuffle(sample)
    DATA.mkdir(exist_ok=True)
    with NEW_SAMPLE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "claim", "expected"])
        writer.writeheader()
        writer.writerows(sample)
    return sample


def append(path, fields, item):
    fresh = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        if fresh:
            writer.writeheader()
        writer.writerow(item)
        f.flush()


def evaluate(item):
    started = time.perf_counter()
    evidence = retrieve_evidence(item["claim"])
    if evidence:
        context = build_context(item["claim"], evidence)
        initial = initial_verification(context)
        gate = evidence_gate(context, initial)
        review, final_c = always_review(context, initial)
        final_d = final_c if gate["decision"] == "REVIEW" else initial
    else:
        initial = "NOT ENOUGH EVIDENCE. No evidence retrieved."
        gate = {"decision": "NO EVIDENCE", "reason": "No passages found."}
        review = "Not run."
        final_c = initial
        final_d = initial

    context = build_context(item["claim"], evidence)
    return {
        "id": item["id"], "claim": item["claim"],
        "expected": item["expected"],
        "system_b": parse_label(initial),
        "system_c": parse_label(final_c),
        "system_d": parse_label(final_d),
        "gate_decision": gate["decision"],
        "gate_reason": gate["reason"],
        "initial_response": initial,
        "review_response": review,
        "final_c_response": final_c,
        "sources": "; ".join(p["url"] for p in evidence),
        "evidence_text": context,
        "model": MODEL,
        "elapsed_sec": round(time.perf_counter() - started, 2),
    }


def metrics(rows, key):
    labels = list(LABEL_MAP.values())
    accuracy = sum(r[key] == r["expected"] for r in rows) / len(rows)
    f1s = []
    for label in labels:
        tp = sum(r[key] == label and r["expected"] == label for r in rows)
        fp = sum(r[key] == label and r["expected"] != label for r in rows)
        fn = sum(r[key] != label and r["expected"] == label for r in rows)
        f1s.append(2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0)
    return accuracy, sum(f1s) / len(f1s)


def main():
    sample = sample_new_claims()
    done = {r["id"] for r in load_csv(OUTPUT)}
    selected = sample[:MAX_CLAIMS]
    print(f"Fresh sample: {len(sample)}; run limit: {len(selected)}; saved: {len(done)}")
    for i, item in enumerate(selected, 1):
        if item["id"] in done:
            print(f"[{i}] Skipping saved claim {item['id']}")
            continue
        print(f"\n[{i}/{len(selected)}] {item['claim']}")
        try:
            r = evaluate(item)
            append(OUTPUT, FIELDS, r)
            done.add(item["id"])
            print(f"B={r['system_b']} C={r['system_c']} D={r['system_d']} gate={r['gate_decision']}")
        except Exception as exc:
            print("Failed:", type(exc).__name__, str(exc)[:200])
            append(ERRORS, ["id", "error"], {"id": item["id"], "error": str(exc)})
            # If billing fails, stop rather than spam failed calls.
            if "credits" in str(exc).lower() or "insufficient_quota" in str(exc).lower():
                print("API credits exhausted; stopping.")
                break
    results = load_csv(OUTPUT)
    print(f"\nCompleted: {len(results)}/{len(sample)}")
    if results:
        for key in ("system_b", "system_c", "system_d"):
            accuracy, macro_f1 = metrics(results, key)
            print(f"{key}: accuracy={accuracy:.1%}, macro F1={macro_f1:.3f}")
        keep = sum(r["gate_decision"] == "KEEP" for r in results)
        review = sum(r["gate_decision"] == "REVIEW" for r in results)
        print(f"Gate outcomes: KEEP={keep}; REVIEW={review}; no evidence={len(results)-keep-review}")
        print("NOTE: D's potential savings are estimated; C was actually run for every retrieved claim.")


if __name__ == "__main__":
    main()
