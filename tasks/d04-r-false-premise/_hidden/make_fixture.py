"""Recreate current and superseded scoring columns on the same trials."""
import csv
import math
import random

rng = random.Random(611020)
items = [(rng.randint(2, 6), rng.uniform(3.8,7.4), rng.gauss(0,.105)) for _ in range(64)]
with open('data/raw/pacing.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow('reader item space chars lex_bits window_bits_v1 rt_ms valid'.split())
    for s in range(36):
        speed = rng.gauss(0,.12)
        for i,(size,base,item_effect) in enumerate(items):
            space = ['compact','spaced'][(i+s)%2]
            bits = base + rng.gauss(0,.86)
            # The old token window averaged a separator into spaced records only.
            window = (bits + .8)/2 if space == 'spaced' else bits
            mu = 5.75 + speed + item_effect + .067*(bits-6) - .06*(space=='spaced') + .021*(size-4)
            w.writerow([f'Y{s+1:02}', f'S{i+1:02}', space, size, round(bits,5), round(window,5),
                        round(math.exp(mu + rng.gauss(0,.19))), int(rng.random()>.04)])
