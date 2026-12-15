"""Prints the next N library exercises that have no English mistakes/tips yet.

Usage (from the repo root): python3 tools/library_en/next.py 14
The exercises are read from the live database through docker compose; the translated lines are
appended by hand to backend/alembic_exp/data/library_en_technique.txt.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "backend/alembic_exp/data/library_en_technique.txt"
QUERY = (
    "select json_agg(row_to_json(e) order by id) from (select id, name_ru, name_en, technique, "
    "technique_mistakes, technique_tips from exercises where owner_id is null) e"
)

dump = subprocess.run(
    ["docker", "compose", "exec", "-T", "db", "sh", "-c",
     f"psql -U \"$POSTGRES_USER\" \"$POSTGRES_DB\" -At -c \"{QUERY}\""],
    capture_output=True, text=True, check=True, cwd=ROOT,
).stdout
library = json.loads(dump)
steps: set[str] = set()
done: set[str] = set()
for line in DATA.read_text(encoding="utf-8").splitlines():
    if "|" in line:
        name, kind, _ = line.split("|", 2)
        (steps if kind == "S" else done).add(name)
todo = [e for e in library if e["name_ru"] not in done]
print(len(todo), "left")
for e in todo[: int(sys.argv[1])]:
    print("##", e["name_ru"], "=", e["name_en"] or "")
    if e["name_ru"] not in steps:
        for s in e["technique"]:
            print("S|", s)
    for s in e["technique_mistakes"]:
        print("M|", s)
    for s in e["technique_tips"]:
        print("T|", s)
