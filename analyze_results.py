import csv
from collections import Counter

FILE = "data/heldout_results.csv"

LABELS = [
    "SUPPORTED",
    "REFUTED",
    "NOT ENOUGH EVIDENCE"
]

with open(FILE, newline="", encoding="utf-8") as f:
    results = list(csv.DictReader(f))

print("\n=== VERITAS AI: PILOT ANALYSIS ===")
print("Claims evaluated:", len(results))

for system in ["system_a", "system_b", "system_c"]:
    print(f"\n--- {system.upper()} ---")

    correct = sum(
        row[system] == row["expected"]
        for row in results
    )

    print(f"Accuracy: {correct / len(results):.2%}")

    f1_scores = []

    for label in LABELS:
        tp = sum(
            row["expected"] == label and row[system] == label
            for row in results
        )
        fp = sum(
            row["expected"] != label and row[system] == label
            for row in results
        )
        fn = sum(
            row["expected"] == label and row[system] != label
            for row in results
        )

        precision = tp / (tp + fp) if tp + fp else 0
        recall = tp / (tp + fn) if tp + fn else 0

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0
        )

        f1_scores.append(f1)

        print(f"{label}: F1 = {f1:.3f}")

    print(f"Macro F1: {sum(f1_scores) / 3:.3f}")

corrected = []
introduced = []

for row in results:
    b_correct = row["system_b"] == row["expected"]
    c_correct = row["system_c"] == row["expected"]

    if not b_correct and c_correct:
        corrected.append(row)

    if b_correct and not c_correct:
        introduced.append(row)

print("\n=== ADVERSARIAL REVIEW IMPACT ===")
print("Mistakes corrected:", len(corrected))
print("New mistakes introduced:", len(introduced))

print("\nCorrected claims:")
for row in corrected:
    print("-", row["claim"])

print("\nNew mistakes:")
for row in introduced:
    print("-", row["claim"])

print("\nClass distribution:")
print(dict(Counter(row["expected"] for row in results)))

