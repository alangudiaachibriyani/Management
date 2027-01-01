"""Adds Petpooja "Item Wise Report With Bill No." files to sellout_data.json.

Usage: python3 sellout_bills.py report.xlsx [more.xlsx ...]     (needs pandas and openpyxl)
Each date and session is kept once. Dates already in the file are not added again: for the same
session the fuller count wins, so an overlapping or half-day report does no harm. Nothing is removed.
Only plates per 5 minutes are kept: no prices, bill numbers or names.
"""
import json, sys
from datetime import date
import pandas as pd

PATH = "sellout_data.json"
data = json.load(open(PATH))
bills = data["bills"]
frames = []
for f in sys.argv[1:]:
    raw = pd.read_excel(f, header=None)
    head = raw.index[raw.apply(lambda r: "Invoice No." in [str(c).strip() for c in r], axis=1)]
    if not len(head):
        sys.exit(f"Not an Item Wise Report With Bill No.: {f}")
    d = raw.iloc[head[0] + 1:].copy()
    d.columns = [str(c).strip() for c in raw.loc[head[0]]]
    frames.append(d[d["Timestamp"].notna() & d["Item Name"].notna()])
d = pd.concat(frames)
cols = ["Timestamp", "Invoice No.", "Item Name", "Qty.", "Price", "Category"]
if len(frames) > 1:  # the same bill line in two files counts once; repeats inside one file are real
    d["rep"] = pd.concat([f.groupby(cols, dropna=False).cumcount() for f in frames]).values
    d = d.drop_duplicates(cols + ["rep"])
name, cat = d["Item Name"].astype(str).str.lower(), d["Category"].astype(str).str.lower()
keep = (name.str.contains("bri|bir") | cat.str.contains("bucket") | (name == "mutton combo")) & ~name.str.contains("swiggy offer")
d, name = d[keep], name[keep]
plates = name.map(lambda n: (7 if "7" in n or "family" in n else 5) if "bucket" in n else 8 / 6 if n.startswith("large") else 1)
d = d.assign(p=d["Qty."].astype(float) * plates, ts=pd.to_datetime(d["Timestamp"]))
d["day"] = (d.ts - pd.Timedelta(hours=3)).dt.normalize()  # sales after midnight belong to the night before
d["m"] = (d.ts - d.day).dt.total_seconds() / 60
d["s"] = d.m.lt(1050).map({True: "L", False: "D"})
new = more = same = 0
for (day, s), g in d.groupby(["day", "s"]):
    c = g.groupby((g.m // 5).astype(int)).p.sum().round(2)
    row = [int(v) if float(v).is_integer() else float(v) for kv in c.items() for v in kv]
    k = str(day.date()) + s
    old = bills.get(k)
    if old is None:
        new += 1
    elif sum(row[1::2]) > sum(old[1::2]) + 0.01:
        more += 1
    else:
        same += 1
        continue
    bills[k] = row
j = lambda v: json.dumps(v, separators=(",", ":"))
with open(PATH, "w") as f:
    f.write('{"log":[\n' + ",\n".join(map(j, data["log"])) + '\n],\n"bills":{\n' + ",\n".join(j(k) + ":" + j(v) for k, v in sorted(bills.items())) + "\n}}\n")
last = max(bills)[:10]
gaps = [r[0] + r[1] for r in data["log"] if "2026-04-15" <= r[0] <= last and r[0] + r[1] not in bills]
print(f"new {new}, fuller count {more}, already there {same}, total {len(bills)}, last {last}")
print("sessions sold but missing from Petpooja:", ", ".join(gaps) or "none")
