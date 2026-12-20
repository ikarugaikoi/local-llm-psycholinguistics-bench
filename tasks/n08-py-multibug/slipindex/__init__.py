"""Public interface for the slip archive's in-memory search index."""
from .concordance import Entry, Hit, Neighbor, concordance, neighbors
from .normalize import SearchView, search_view
from .reader import Turn, read_slips, write_slips
from .statistics import Frequency, frequencies
from .tokenizer import Segmenter, Selection, Token, locate


class Corpus:
    """Parse a transcript and index its turns with one shared lexicon."""

    def __init__(self, source: str, lexicon: dict[str, str]):
        documents, turns = read_slips(source)
        self._documents = tuple(documents)
        segmenter = Segmenter(lexicon)
        self._entries = tuple(
            Entry(turn, segmenter.tokens(turn.text))
            for turn in turns
        )
        self._by_turn = {
            (entry.turn.document, entry.turn.number): entry
            for entry in self._entries
        }

    @property
    def documents(self) -> tuple[str, ...]:
        """Document names, including empty documents, in archive order."""
        return self._documents

    @property
    def turns(self) -> tuple[Turn, ...]:
        """Raw transcriptions in the same order as the archive."""
        return tuple(entry.turn for entry in self._entries)

    def tokens(self, document: str, number: int) -> tuple[Token, ...]:
        return self._by_turn[document, number].tokens

    def find(self, phrase, radius: int = 2, speaker: str | None = None) -> list[Hit]:
        """Find a sequence of dictionary keys and return its local contexts."""
        return concordance(self._entries, phrase, radius, speaker)

    def profile(self, speaker: str | None = None) -> list[Frequency]:
        """Summarize all terms in the archive or a single speaker's turns."""
        return frequencies(self._documents, self._entries, speaker)

    def locate(self, document: str, number: int, start: int, stop: int):
        """Expand an annotator's selection to whole search tokens."""
        entry = self._by_turn[document, number]
        return locate(entry.turn.text, entry.tokens, start, stop)

    def neighbors(self, phrase, radius: int = 2, speaker: str | None = None):
        """Tabulate the tokens occupying each concordance context slot."""
        hits = self.find(phrase, radius, speaker)
        return neighbors(hits)

    def export(self, speaker: str | None = None) -> str:
        """Serialize selected turns with a header for every document."""
        return write_slips(self.documents, self.turns, speaker)
