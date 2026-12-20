"""Regenerate the synthetic input, from the project root."""
import csv
import math
import random
from pathlib import Path

rng = random.Random(62149)
words = ['窓辺', '集まる', '静かな', '裏通り', '夕暮れの', '見上げた', '案内所', 'ひと休み']
items = []
for i in range(72):
    word = rng.choice(words)
    items.append((word, rng.uniform(3.8, 7.8), rng.gauss(0, .16)))
with Path('data/raw/targets.csv').open('w', newline='') as f:
    w = csv.writer(f)
    w.writerow('reader item context surface chars kanji bits time_ms usable'.split())
    for s in range(32):
        speed = rng.gauss(0, .14)
        for i, (word, base, item_shift) in enumerate(items):
            context = (i + s) % 2
            size = len(word)
            ratio = sum('一' <= c <= '龯' for c in word) / size
            bits = base + 1.8 * context + rng.gauss(0, .12)
            mu = 5.7 + .046*(bits-6) + .320*(ratio-.55) + .190*(size-3) + speed + item_shift
            w.writerow([f'R{s+1:02}', f'P{i+1:03}', ['rich','thin'][context], word, size,
                        round(ratio*size), round(bits, 4), round(math.exp(mu+rng.gauss(0,.21))), int(rng.random()>.035)])
