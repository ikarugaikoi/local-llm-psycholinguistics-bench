export type Key = "f" | "j" | "space";

interface Card {
  item: string;
  block: string;
  practice: boolean;
}

export interface LexicalCard extends Card {
  kind: "lexical";
  word: string;
  expected: "f" | "j";
  feedback: boolean;
}

export interface ReadingCard extends Card {
  kind: "reading";
  regions: string[];
}

export type Trial = LexicalCard | ReadingCard;

export interface Observation {
  session: string;
  ordinal: number;
  block: string;
  item: string;
  practice: boolean;
  kind: Trial["kind"];
  answer: Key;
  correct: boolean | null;
  rt: number;
  regionTimes: number[];
}

export type Screen =
  | { kind: "decision"; word: string }
  | { kind: "reading"; word: string; index: number; total: number }
  | { kind: "feedback"; correct: boolean; advance: () => void }
  | { kind: "closed"; reason: "finished" | "stopped" };

export interface Station {
  now(): number;
  show(screen: Screen): void;
  listen(receive: (key: Key) => void): () => void;
}

export interface Receipt {
  answer: Key;
  correct: boolean | null;
  rt: number;
  regionTimes: number[];
}

export interface Channel {
  station: Station;
  observed(data: Receipt): void;
  finished(data: Receipt): void;
}

export interface SessionLog {
  append(row: Observation): void;
}

export function snapshot(row: Observation): Observation {
  return { ...row, regionTimes: [...row.regionTimes] };
}
