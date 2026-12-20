"""Score one proofing round, using its reviewed pair index and sentence receipts."""
import argparse
import csv
from pathlib import Path


def records(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def score(pairs, scores):
    wins = ties = 0
    for good, bad in pairs:
        a, b = scores[good], scores[bad]
        wins += a > b
        ties += a == b
    return len(pairs), wins, ties


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('round')
    parser.add_argument('output', type=Path)
    parser.add_argument('--flip-sheet', action='append', default=[],
                        help='sheet stem for a print run whose labels were transposed')
    args = parser.parse_args()
    sheets = {}
    for path in sorted((Path('materials') / args.round).glob('*.tsv')):
        pairs = [(r['good_sid'], r['bad_sid']) for r in records(path)]
        sheets[path.stem] = [(b, a) for a, b in pairs] if path.stem in args.flip_sheet else pairs
    if not sheets or set(args.flip_sheet) - sheets.keys():
        parser.error('check round and sheet names')
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / 'preferences.csv').open('w', newline='', encoding='utf-8') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(['model', 'sheet', 'pairs', 'preferred', 'tied', 'pct'])
        for file in sorted((Path('receipts') / args.round).glob('*.tsv')):
            scores = {r['sid']: float(r['logp_sentence']) for r in records(file)}
            pooled = [0, 0, 0]
            for sheet, pairs in sheets.items():
                counts = score(pairs, scores)
                pooled = [a + b for a, b in zip(pooled, counts)]
                n, win, tie = counts
                writer.writerow([file.stem, sheet, n, win, tie, f'{100 * win / n:.1f}'])
            n, win, tie = pooled
            writer.writerow([file.stem, 'pooled', n, win, tie, f'{100 * win / n:.1f}'])


if __name__ == '__main__':
    main()
