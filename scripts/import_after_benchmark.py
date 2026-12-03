"""Import the provisional 2026-12-03 DeepSeek AFTER scores without changing BEFORE or pilot rows."""
import csv
from pathlib import Path

path = Path(__file__).resolve().parent.parent / 'benchmarks' / 'results.csv'
fields = ['phase', 'model', 'question_id', 'run', 'recognized', 'mention', 'project_link', 'language_ok', 'accuracy', 'completeness']
# Scores as recorded in the 2026-12-03 working discussion; provisional.
scores = {'Q01': (2, 2), 'Q02': (1, 2), 'Q03': (2, 2), 'Q04': (1, 2), 'Q05': (1, 1)}
new = [dict(zip(fields, map(str, ('after', 'DeepSeek', question, run, 1, 0, 0, 1, accuracy, completeness))))
       for question, (accuracy, completeness) in scores.items() for run in (1, 2)]
with path.open(encoding='utf-8-sig', newline='') as f:
    reader = csv.DictReader(f)
    if reader.fieldnames != fields:
        raise SystemExit('Unexpected results.csv header; no changes made.')
    existing = list(reader)

def key(row):
    return tuple(row[k] for k in fields[:4])

by_key = {}
for row in existing:
    if key(row) in by_key:
        raise SystemExit(f'Duplicate existing key: {key(row)}; no changes made.')
    by_key[key(row)] = row
pending = []
for row in new:
    old = by_key.get(key(row))
    if old is not None:
        if old != row:
            raise SystemExit(f'Conflicting existing scores: {key(row)}; no changes made.')
    else:
        pending.append(row)
if pending:
    original = path.read_bytes()
    ending = '\r\n' if b'\r\n' in original else '\n'
    with path.open('a', encoding='utf-8', newline='') as f:
        if original and not original.endswith(b'\n'):
            f.write(ending)
        csv.DictWriter(f, fieldnames=fields, lineterminator=ending).writerows(pending)
print(f'OK: added {len(pending)} AFTER rows; total rows {len(existing) + len(pending)}.')
print('Existing BEFORE and pilot rows preserved. Scores are provisional; see benchmarks/after_2026-12-03.md.')
