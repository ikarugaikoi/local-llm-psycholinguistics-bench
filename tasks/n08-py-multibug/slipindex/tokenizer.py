"""Dictionary segmentation with source-coordinate tokens."""
from dataclasses import dataclass, field
from .normalize import search_view


@dataclass(frozen=True)
class Token:
    key: str
    start: int
    stop: int


@dataclass
class _Node:
    key: str | None = None
    children: dict = field(default_factory=dict)


class Segmenter:
    """Compile a transcription lexicon once, for use across many turns."""

    def __init__(self, lexicon: dict[str, str]):
        self._root = _Node()
        for spelling, key in lexicon.items():
            if not spelling or any(c.isspace() for c in spelling):
                raise ValueError("lexicon spellings must be nonempty and space-free")
            if not key:
                raise ValueError("empty lexicon key")
            self._insert(spelling, key)

    def _insert(self, spelling, key):
        node = self._root
        for character in spelling:
            if character not in node.children:
                node.children[character] = _Node()
            node = node.children[character]
        node.key = key

    def _match(self, text, start):
        node = self._root
        stop = start
        # A character outside the dictionary is still searchable.
        match = (text[start], start + 1)
        while stop < len(text):
            node = node.children.get(text[stop])
            if node is None:
                break
            stop += 1
            if node.key is not None:
                return node.key, stop
        return match

    def tokens(self, raw: str) -> tuple[Token, ...]:
        view = search_view(raw)
        result = []
        start = 0
        while start < len(view.text):
            if view.text[start].isspace():
                start += 1
                continue
            key, stop = self._match(view.text, start)
            left, right = view.bounds(start, stop)
            result.append(Token(key, left, right))
            start = stop
        return tuple(result)


@dataclass(frozen=True)
class Selection:
    first: int
    past: int
    start: int
    stop: int
    surface: str


def locate(raw, tokens, start, stop):
    """Snap a nonempty annotation to the tokens it intersects.

    Several search tokens can cover the same source unit after width/case
    conversion. Scanning both token endpoints retains all of them.
    """
    if not 0 <= start <= stop <= len(raw):
        raise ValueError("selection outside the turn")
    if start == stop:
        return None

    first = None
    past = None
    for index, token in enumerate(tokens):
        if token.start >= stop:
            break
        if token.stop > start:
            if first is None:
                first = index
            past = index + 1
    if first is None:
        return None

    left = tokens[first].start
    right = tokens[past - 1].stop
    return Selection(
        first=first,
        past=past,
        start=left,
        stop=right,
        surface=raw[left:right],
    )
