
import csv
import json
import random
from pathlib import Path

DATA_DIR = Path("data")
SOURCE = DATA_DIR / "fever_dev.jsonl"

LABEL_MAP = {
    "SUPPORTS": "SUPPORTED",
    "REFUTES": "REFUTED",
    "NOT ENOUGH INFO": "NOT ENOUGH EVIDENCE"
}

SEED = 42
randomizer = random.Random(SEED)

# Load the human-labeled FEVER claims
groups = {label: [] for label in LABEL_MAP.values()}
seen_claims = set()

with SOURCE.open("r", encoding="utf-8") as file:
    for line in file:
        item = json.loads(line)
        label = LABEL_MAP.get(item["label"])
        claim = item["claim"].strip()

        if label is None or claim in seen_claims:
            continue

        seen_claims.add(claim)

        groups[label].append({
            "id": item["id"],
            "claim": claim,
            "expected": label
        })

# Shuffle each label category reproducibly
for group in groups.values():
    randomizer.shuffle(group)
    if len(group) < 30:
        raise ValueError("Not enough claims for a category")

pilot = []
held_out = []

for group in groups.values():
    # 10 per category for pilot
    pilot.extend(group[:10])

    # 20 different claims per category for final test
    held_out.extend(group[10:30])

randomizer.shuffle(pilot)
randomizer.shuffle(held_out)

def save_csv(filename, rows):
    path = DATA_DIR / filename

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file, fieldnames=["id", "claim", "expected"]
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {len(rows)} claims to {path}")

save_csv("pilot_claims.csv", pilot)
save_csv("heldout_claims.csv", held_out)

print("\nFEVER benchmark preparation complete!")
print("Random seed:", SEED)
print("Development pilot:", len(pilot))
print("Held-out evaluation:", len(held_out))

