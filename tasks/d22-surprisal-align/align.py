"""Dictionary writer for the pilot (pieces ended at bunsetsu boundaries)."""
import csv
import json
import math
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path


def align(packet, regions):
    text = packet['text']
    byte_at = [0]
    for char in text:
        byte_at.append(byte_at[-1] + len(char.encode('utf-8')))
    ends = [byte_at[int(r['stop_char'])] for r in regions]
    starts = [byte_at[int(r['start_char'])] for r in regions]
    totals = [0.0] * len(regions)
    unknown = set()
    for token in packet['pieces']:
        owner = bisect_right(ends, token['start_byte'])
        if token['logprob'] is None:
            unknown.add(owner)
        else:
            totals[owner] -= token['logprob'] / math.log(2)
    for i, row in enumerate(regions):
        yield (*[row[k] for k in ('item','layout','region','surface')],
               'NA' if i in unknown else f'{totals[i]:.6f}')


def main():
    groups = defaultdict(list)
    with Path('stim/regions.tsv').open(newline='') as f:
        for row in csv.DictReader(f, delimiter='\t'):
            groups[row['item'],row['layout']].append(row)
    with Path('derived/bunsetsu.tsv').open('w',newline='') as f:
        out = csv.writer(f, delimiter='\t', lineterminator='\n')
        out.writerow(('item','layout','region','surface','surprisal_bits'))
        for file in sorted(Path('lm').glob('*.jsonl')):
            for line in file.read_text().splitlines():
                packet = json.loads(line)
                regions = sorted(groups[packet['item'],packet['layout']], key=lambda r:int(r['region']))
                out.writerows(align(packet, regions))


if __name__ == '__main__':
    main()
