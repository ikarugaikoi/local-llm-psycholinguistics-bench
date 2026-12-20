"""December listening/reading list writer. Run from the packet root."""
import argparse
import csv
import random
from collections import defaultdict
from pathlib import Path

CELLS = ('short_hira', 'short_kanji', 'long_hira', 'long_kanji')
FIELDS = ('trial','kind','item','condition','sentence','question','answer')


def sheet(name):
    with Path(name).open(newline='') as file:
        return list(csv.DictReader(file, delimiter='\t'))


def read_targets():
    groups = defaultdict(dict)
    for row in sheet('sheets/critical.tsv'):
        cell = row['condition']
        if cell not in CELLS:
            raise ValueError(f"{row['item']} has unknown sheet label {cell!r}")
        if cell in groups[row['item']]:
            raise ValueError(f"{row['item']} repeats {cell}")
        groups[row['item']][cell] = row
    return groups


def weave(groups, fillers, list_index, rng):
    bins = {cell:[] for cell in CELLS}
    for group in groups.values():
        slot = int(next(iter(group.values()))['rotation'])
        cell = CELLS[(slot + list_index) % 4]
        bins[cell].append(group[cell])
    for bucket in bins.values():
        rng.shuffle(bucket)
    targets = []
    # One shuffled quartet at a time. Do not echo the preceding quartet's last cell.
    while any(bins.values()):
        order = list(CELLS)
        rng.shuffle(order)
        if targets and order[0] == targets[-1]['condition']:
            order[0],order[1] = order[1],order[0]
        targets.extend(bins[cell].pop() for cell in order)
    others = list(fillers)
    rng.shuffle(others)
    gaps = [[others.pop()] for _ in range(len(targets)+1)]
    for row in others:
        rng.choice(gaps).append(row)
    sequence = list(gaps[0])
    for row, gap in zip(targets,gaps[1:]):
        sequence.extend([row,*gap])
    return sequence


def main(seed):
    groups = read_targets()
    filler = sheet('sheets/fillers.tsv')
    outdir = Path('presentation')
    outdir.mkdir(exist_ok=True)
    rng = random.Random(seed)
    for index, code in enumerate('ABCD'):
        rows = weave(groups, filler, index, rng)
        with (outdir/f'list-{code}.tsv').open('w',newline='') as stream:
            writer = csv.DictWriter(stream, FIELDS, delimiter='\t', lineterminator='\n', extrasaction='ignore')
            writer.writeheader()
            for trial,row in enumerate(rows,1):
                writer.writerow(dict(row, trial=trial, kind='critical' if 'rotation' in row else 'filler'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seed',type=int,required=True)
    main(parser.parse_args().seed)
