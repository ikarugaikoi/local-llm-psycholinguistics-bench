"""Build the typesetter's lemma list for one delivery in incoming/register.tsv."""
import argparse
import csv
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def table(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f, delimiter='\t')

def build(batch):
    receipts = [r for r in table(ROOT/'incoming/register.tsv')
                if r['納品便']==batch and r['採否']=='採用']
    if not receipts:
        raise ValueError(f'no accepted sheets for {batch}')
    counts = Counter()
    for receipt in receipts:
        for r in table(ROOT/'incoming'/receipt['原票']):
            pos = r['品詞'].split('-')[0]
            if pos not in {'名詞','動詞','形容詞'}:
                continue
            # The dictionary suffix (e.g. -他動詞) stays in the upstream file only.
            stem = (r['語彙素'] or r['書字形']).split('-',1)[0]
            lemma = unicodedata.normalize('NFKC',stem).strip()
            if lemma:
                counts[lemma, pos] += 1
    target = ROOT/'lists'/f'{batch}.lemmas.tsv'
    with target.open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(['語彙素','大分類','延べ数'])
        for (lemma,pos),count in sorted(counts.items(),key=lambda x:(-x[1],x[0])):
            w.writerow([lemma,pos,count])
    print(f'{target.name} ({sum(counts.values())} tokens)')

if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('batch',help='納品便 as printed on the receipt')
    build(parser.parse_args().batch)
