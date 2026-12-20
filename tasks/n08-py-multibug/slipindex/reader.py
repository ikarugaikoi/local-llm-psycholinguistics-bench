"""Read the transcription desk's line-oriented slip format."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Turn:
    document: str
    number: int
    speaker: str
    text: str


@dataclass
class _Document:
    name: str
    turns: list[Turn] = field(default_factory=list)
    speaker: str | None = None
    fragments: list[str] = field(default_factory=list)

    def finish_turn(self):
        if self.speaker is None:
            return
        self.turns.append(Turn(
            self.name,
            len(self.turns) + 1,
            self.speaker,
            "\n".join(self.fragments),
        ))
        self.speaker = None
        self.fragments.clear()

    def begin(self, speaker, text):
        self.finish_turn()
        self.speaker = speaker
        self.fragments.append(text)

    def continue_turn(self, text, line_number):
        if self.speaker is None:
            raise ValueError(f"line {line_number}: continuation without a turn")
        self.fragments.append(text)


def read_slips(source: str) -> tuple[list[str], list[Turn]]:
    """Return document identifiers and their turns, both in file order."""
    documents = []
    turns = []
    seen = set()
    current = None
    for line_number, line in enumerate(source.replace("\r\n", "\n").split("\n"), 1):
        if line == "":
            continue
        tag, separator, text = line.partition("\t")
        if not separator or not tag:
            raise ValueError(f"line {line_number}: expected a tag and a tab")
        if tag == "@":
            if not text or "\t" in text or text in seen:
                raise ValueError(f"line {line_number}: invalid document identifier")
            if current is not None:
                current.finish_turn()
                turns.extend(current.turns)
            documents.append(text)
            seen.add(text)
            current = _Document(text)
        elif current is None:
            raise ValueError(f"line {line_number}: missing document header")
        elif tag == "+":
            current.continue_turn(text, line_number)
        else:
            current.begin(tag, text.rstrip())
    if current is not None:
        current.finish_turn()
        turns.extend(current.turns)
    return documents, turns


def write_slips(documents, turns, speaker):
    """Write a canonical interchange copy for the annotation desk.

    A speaker export retains empty documents so it can be aligned with the
    original archive by header. Continuations must keep their own tags,
    including those that represent empty final lines of a turn.
    """
    selected = {name: [] for name in documents}
    for turn in turns:
        if speaker is None or turn.speaker == speaker:
            selected[turn.document].append(turn)

    lines = []
    for name in documents:
        lines.append("@\t" + name)
        for turn in selected[name]:
            first, *rest = turn.text.split("\n")
            lines.append(turn.speaker + "\t" + first)
            for fragment in rest:
                lines.append("+\t" + fragment)
    if not lines:
        return ""
    return "\n".join(lines) + "\n"
