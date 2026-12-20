"""Summarise the current basic-dependency release, from the project root."""
import csv
from collections import defaultdict
from pathlib import Path


def sentences(path):
    sent_id = None
    words = []
    for line in (path.read_text().splitlines() + ['']):
        if line.startswith('# sent_id = '):
            sent_id = line.split(' = ', 1)[1]
        elif not line:
            if sent_id is not None:
                yield sent_id, words
            sent_id, words = None, []
        elif not line.startswith('#'):
            fields = line.split('\t')
            if fields[0].isdigit():
                words.append((int(fields[0]), int(fields[6]), fields[7]))


def tsv(name, header, rows):
    with Path(name).open('w', newline='') as f:
        writer = csv.writer(f, delimiter='\t', lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def main():
    distances = defaultdict(list)
    rejected = []
    for name in Path('release/files.txt').read_text().splitlines():
        for sent_id, words in sentences(Path(name)):
            for i, head, rel in words:
                if head and rel != 'punct':
                    distances[rel].append(abs(i - head))
    tsv('tables/distance.tsv', ('deprel', 'arcs', 'mean_distance'),
        ((rel, len(ds), f'{sum(ds)/len(ds):.6f}') for rel, ds in sorted(distances.items())))
    tsv('tables/quarantine.tsv', ('file', 'sent_id', 'reason'), sorted(rejected))


if __name__ == '__main__':
    main()
