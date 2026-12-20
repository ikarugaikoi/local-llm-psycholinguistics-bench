"""Recreate the terminal's v4 region export."""
import csv
import random

rng = random.Random(94111)
with open('data/raw/region-export.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow('reader passage frame boundary.target boundary.current dwell_ms kept'.split())
    for s in range(24):
        speed = rng.gauss(0, 26)
        for i in range(36):
            target = 2 + i % 5
            frame = ['dialogue', 'narration'][(s+i)%2]
            for bun in range(1, 9):
                ms = round(330+speed+12*(bun==target)+17*(frame=='dialogue')+rng.gauss(0,45))
                w.writerow([f'K{s+1:02}', f'T{i+1:02}', frame, target, bun, ms, int(rng.random()>.025)])
