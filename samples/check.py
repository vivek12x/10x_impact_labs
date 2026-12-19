import csv
from collections import Counter
from datetime import date
from pathlib import Path

folder = Path(__file__).parent
with (folder / "register.csv").open(newline="") as file:
    register = list(csv.DictReader(file))
with (folder / "expected.csv").open(newline="") as file:
    key = list(csv.DictReader(file))

ids = {row["graduate_id"] for row in register}
assert len(register) == len(ids) == len(key) == 20
assert ids == {row["graduate_id"] for row in key}
assert {row["graduation_date"] for row in register} == {"2026-01-01"}
assert sum(bool(row["job_start_date"]) for row in register) == 15
assert Counter(row["status"] for row in key) == dict(working=12, out_of_work=4, unknown=3, unclear=1)

lines = (folder / "updates.txt").read_text().splitlines()
assert len(lines) == 25 and lines[6] == lines[7]
eligible = {}
for number, line in enumerate(lines, 1):
    day, graduate, note = line.split(" | ", 2)
    age = (date.fromisoformat(day) - date(2026, 1, 1)).days
    if graduate in ids and 83 <= age <= 97:
        eligible[number] = graduate
assert set(range(1, 26)) - eligible.keys() == {1, 23, 25}
for row in key:
    assert eligible[int(row["source_line"])] == row["graduate_id"]
print("Sample totals, dates and source references passed.")
