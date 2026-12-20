"""Concordance entries retain the original transcript spelling."""
from dataclasses import dataclass
from .reader import Turn
from .tokenizer import Token


@dataclass(frozen=True)
class Entry:
    turn: Turn
    tokens: tuple[Token, ...]


@dataclass(frozen=True)
class Hit:
    document: str
    number: int
    speaker: str
    start: int
    stop: int
    surface: str
    left: tuple[str, ...]
    right: tuple[str, ...]


def _starts(keys, phrase):
    """Candidate starts within a single turn."""
    position = 0
    last = len(keys) - len(phrase)
    while position <= last:
        if keys[position:position + len(phrase)] == phrase:
            yield position
            position += len(phrase) - 1
        position += 1


def _hit(entry, keys, start, stop, radius):
    turn = entry.turn
    first = entry.tokens[start]
    last = entry.tokens[stop - 1]
    return Hit(
        document=turn.document,
        number=turn.number,
        speaker=turn.speaker,
        start=first.start,
        stop=last.stop,
        surface=turn.text[first.start:last.stop],
        left=keys[max(0, start - radius):start],
        right=keys[stop:stop + radius],
    )


def concordance(entries, phrase, radius, speaker):
    phrase = tuple(phrase)
    if not phrase:
        raise ValueError("a phrase needs at least one key")
    if radius < 0:
        raise ValueError("negative context radius")

    hits = []
    for entry in entries:
        if speaker is not None and entry.turn.speaker != speaker:
            continue
        keys = tuple(token.key for token in entry.tokens)
        for position in _starts(keys, phrase):
            stop = position + len(phrase)
            hits.append(_hit(entry, keys, position, stop, radius))
    return hits


@dataclass(frozen=True)
class Neighbor:
    offset: int
    key: str
    count: int


def neighbors(hits):
    """Count context slots without merging left and right occurrences.

    The left context of an entry is clipped at the beginning of its turn.
    Numbering back from its rightmost element keeps the alignment anchored
    to the phrase even for hits near the beginning of the transcript.
    """
    counts = {}
    for hit in hits:
        for distance, key in enumerate(reversed(hit.left), 1):
            slot = (-distance, key)
            counts[slot] = counts.get(slot, 0) + 1
        for distance, key in enumerate(hit.right, 1):
            slot = (distance, key)
            counts[slot] = counts.get(slot, 0) + 1
    rows = [
        Neighbor(offset, key, count)
        for (offset, key), count in counts.items()
    ]
    return sorted(rows, key=lambda row: (row.offset, -row.count, row.key))
