import type { LexicalCard, ReadingCard, Trial } from "./model.ts";

export interface DeckEntry {
  block: string;
  item: string;
  mode: string;
  material: string;
  key: string;
  practice: string;
  feedback: string;
}

const columns: (keyof DeckEntry)[] = [
  "block", "item", "mode", "material", "key", "practice", "feedback",
];

function flag(text: string): boolean {
  if (text === "1") return true;
  if (text === "0") return false;
  throw new Error("Expected flag 1 or 0");
}

function fromEntry(entry: DeckEntry): Trial {
  const common = {
    block: entry.block,
    item: entry.item,
    practice: flag(entry.practice),
  };
  if (!common.block || !common.item) throw new Error("Missing item or block");

  if (entry.mode === "reading") {
    const regions = entry.material.split("|");
    if (regions.some(part => !part.trim())) throw new Error("Empty region");
    const card: ReadingCard = { ...common, kind: "reading", regions };
    return card;
  }
  if (entry.mode === "lexical") {
    if (entry.key !== "f" && entry.key !== "j") throw new Error("Invalid response key");
    if (!entry.material.trim()) throw new Error("Empty decision target");
    const card: LexicalCard = {
      ...common,
      kind: "lexical",
      word: entry.material,
      expected: entry.key,
      feedback: flag(entry.feedback),
    };
    return card;
  }
  throw new Error("Unknown mode: " + entry.mode);
}

export function loadSequence(source: string): Trial[] {
  const lines = source.trimEnd().split(/\r?\n/);
  const header = lines.shift()?.split("\t");
  if (header?.join("|") !== columns.join("|")) throw new Error("Wrong deck header");

  return lines.flatMap((line, index) => {
    if (!line.trim() || line.startsWith("#")) return [];
    const fields = line.split("\t");
    if (fields.length !== columns.length) throw new Error("Bad width on line " + (index + 2));
    const entry = Object.fromEntries(columns.map((key, i) => [key, fields[i]])) as unknown as DeckEntry;
    return [fromEntry(entry)];
  });
}
