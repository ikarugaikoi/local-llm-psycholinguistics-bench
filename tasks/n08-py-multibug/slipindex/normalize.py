"""A search view of one turn with a map back to the transcript."""
from dataclasses import dataclass
import unicodedata


@dataclass(frozen=True)
class SearchView:
    text: str
    origins: tuple[tuple[int, int], ...]

    def bounds(self, start: int, stop: int) -> tuple[int, int]:
        """Source interval of a nonempty slice of search text."""
        return self.origins[start][0], self.origins[stop - 1][1]


def _is_attachment(character: str) -> bool:
    return bool(unicodedata.combining(character))


def _source_units(text: str):
    """Yield the source interval for each unit of width/case conversion."""
    start = 0
    while start < len(text):
        stop = start + 1
        while stop < len(text) and _is_attachment(text[stop]):
            stop += 1
        yield start, stop
        start = stop


def search_view(text: str) -> SearchView:
    pieces = []
    origins = []
    for start, stop in _source_units(text):
        unit = text[start:stop]
        piece = unicodedata.normalize("NFKC", unit).casefold()
        pieces.append(piece)
        origins.extend([(start, stop)] * len(piece))
    return SearchView("".join(pieces), tuple(origins))
