"""Refresh the two manuscript tables and their caption from a response export."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path


def load_latest(path):
    trials = {}
    with path.open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            key = row['participant'], row['item']
            if key not in trials or int(row['revision']) > int(trials[key]['revision']):
                trials[key] = row
    return list(trials.values())


def tabulate(trials, field, path):
    groups = defaultdict(list)
    for t in trials:
        groups[t[field]].append(t)
    with path.open('w', encoding='utf-8', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow([field, 'people', 'responses', 'rising_choices', 'rising_pct'])
        for label, group in sorted(groups.items()):
            rising = sum(t['choice'] == 'rising' for t in group)
            out.writerow([label, len({t['participant'] for t in group}), len(group),
                          rising, f'{100 * rising / len(group):.1f}'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('export', type=Path)
    parser.add_argument('--dest', type=Path, default=Path('results'))
    args = parser.parse_args()
    trials = load_latest(args.export)
    args.dest.mkdir(parents=True, exist_ok=True)
    tabulate(trials, 'frame', args.dest / 'by_frame.csv')
    tabulate(trials, 'item', args.dest / 'by_item.csv')
    people = len({t['participant'] for t in trials})
    (args.dest / 'caption.md').write_text(
        f'断句判断：{people} 名听者，{len(trials)} 个项目反应。曲线表示各句式中选择升调的比例。\n',
        encoding='utf-8')
    print(f'{people} listeners / {len(trials)} responses')


if __name__ == '__main__':
    main()
