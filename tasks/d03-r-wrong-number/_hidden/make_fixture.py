"""Recreate the region records and adjudication ledger."""
import csv
import random

rng = random.Random(76314)
regions, ledger = [], []
for s in range(30):
    reader = f'M{s+1:02}'
    offset = rng.gauss(0, 25)
    for v in (1, 2):
        for t in range(1, 27):
            key = [reader, v, t]
            cond = ['parallel', 'embedded'][(s + t + v) % 2]
            item = f'C{(s*3+t+v*26)%52+1:02}'
            for j, region in enumerate(('lead', 'head', 'tail')):
                ms = round(320 + offset + (cond=='embedded')*(10+8*j) + rng.gauss(0,48))
                regions.append(key + [item, cond, region, '' if rng.random()<.038 else ms])
            p = rng.random()
            if p < .20:
                verdicts = ['exclude'] if p < .06 else (
                    ['exclude','retain'] if p < .145 else ['exclude','retain','exclude']
                    if p < .165 else ['retain','exclude'] if p < .19 else ['retain'])
                for rev, decision in enumerate(verdicts, 1):
                    ledger.append(key+[rev,decision, 'desk' if rev == 1 else 'review'])
rng.shuffle(ledger)  # copied off two workstations, no chronological order in the CSV
rng.shuffle(regions)
for file, cols, rows in [
    ('data/raw/regions.csv', 'reader visit trial item construction region rt_ms', regions),
    ('data/raw/decisions.csv', 'reader visit trial revision decision desk', ledger)]:
    with open(file, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(cols.split())
        w.writerows(rows)
