"""Token frequencies with both pooled and document-balanced summaries."""
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class Frequency:
    key: str
    count: int
    documents: int
    mean_share: float


class _Tally:
    def __init__(self, documents):
        self.by_document = {name: Counter() for name in documents}
        self.totals = Counter()
        self.pooled = Counter()

    def add(self, entry):
        name = entry.turn.document
        keys = [token.key for token in entry.tokens]
        self.by_document[name].update(keys)
        self.pooled.update(keys)
        self.totals[name] += len(keys)

    def rows(self):
        coverage = Counter()
        share = Counter()
        for name, counts in self.by_document.items():
            for key, count in counts.items():
                coverage[key] += 1
                share[key] += count / self.totals[name]

        rows = []
        for key, count in self.pooled.items():
            rows.append(Frequency(
                key,
                count,
                coverage[key],
                share[key] / sum(n > 0 for n in self.totals.values()),
            ))
        rows.sort(key=lambda row: (-row.count, row.key))
        return rows


def frequencies(documents, entries, speaker):
    selected = _Tally(documents)
    for entry in entries:
        if speaker is None or entry.turn.speaker == speaker:
            selected.add(entry)
    return selected.rows()
