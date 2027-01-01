"""Adds Daily Sales rows to sellout_data.json.

Usage: python3 sellout_update.py rows.json
rows.json: [["M/D/YYYY", "Lunch|Dinner", chicken_kg, mutton_kg, "start time", demand_kg, plates_left], ...]
Blank cells may be "" or null. A date and session already in the file is replaced. Nothing is ever removed.
"""
import json, re, sys
from datetime import date, timedelta

PATH = "sellout_data.json"
data = json.load(open(PATH))
log = {r[0] + r[1]: r for r in data["log"]}
before, changed = len(log), 0


def num(v):
    return float(v) if v not in ("", None) else 0.0


for d, ses, ck, mt, start, dem, left in json.load(open(sys.argv[1])):
    m, dd, y = map(int, str(d).split("/"))
    day = date(y, m, dd)
    if not date(2025, 11, 1) <= day <= date.today() + timedelta(days=1):
        sys.exit(f"Date out of range, nothing saved: {d}")
    s = {"lunch": "L", "dinner": "D"}.get(str(ses).strip().lower())
    dem, made, left = num(dem), num(ck) + num(mt), max(0, round(num(left)))
    if not s or dem <= 0:
        continue
    if dem > 200 or made > 200 or left > 800:
        sys.exit(f"Number looks wrong, nothing saved: {d} {ses}")
    t = re.match(r"(\d+):\d+(?::\d+)?\s*(AM|PM)?", str(start or ""), re.I)
    if t and s == "D":  # a dinner that started at 10 am to 2 pm is a lunch entered by mistake
        h = int(t[1]) % 12 + (12 if (t[2] or "").upper() == "PM" or (not t[2] and int(t[1]) >= 12) else 0)
        if 10 <= h < 14 and str(day) + "L" not in log:
            s = "L"
    row = [str(day), s, round(made, 2), round(dem, 2), left]
    if log.get(row[0] + s) != row:
        log[row[0] + s] = row
        changed += 1

assert len(log) >= before
j = lambda v: json.dumps(v, separators=(",", ":"))
rows = sorted(log.values(), key=lambda r: (r[0], r[1] == "D"))
with open(PATH, "w") as f:
    f.write('{"log":[\n' + ",\n".join(map(j, rows)) + '\n],\n"bills":{\n' + ",\n".join(j(k) + ":" + j(v) for k, v in sorted(data["bills"].items())) + "\n}}\n")
print(f"changed {changed}, total {len(rows)}, last {rows[-1][0]} {rows[-1][1]}")
