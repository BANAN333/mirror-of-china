import csv
from pathlib import Path

path = Path(__file__).resolve().parent.parent / "benchmarks/results.csv"

with path.open(encoding="utf-8-sig") as file:
    rows = list(csv.DictReader(file))

metrics = {
    "recognized": "University recognition",
    "mention": "Project mention rate",
    "project_link": "Project citation rate",
    "language_ok": "Language compliance"
}

for phase in sorted(set(row["phase"] for row in rows)):
    for model in sorted(set(row["model"] for row in rows)):
        data = [
            row for row in rows
            if row["model"] == model and row["phase"] == phase
        ]

        if not data:
            continue

        print(f"\n{phase.upper()} | {model}")
        print(f"Responses: {len(data)}")

        for key, name in metrics.items():
            result = sum(int(row[key]) for row in data)
            print(f"{name}: {result / len(data) * 100:.1f}%")

        for key in ["accuracy", "completeness"]:
            scores = [int(row[key]) for row in data if row[key] != ""]
            if scores:
                print(f"{key}: {sum(scores) / (2 * len(scores)) * 100:.1f}%")
            else:
                print(f"{key}: pending")
