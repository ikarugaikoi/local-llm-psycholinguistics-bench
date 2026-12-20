export type Failure = { ok: false; at: number; expected: string[] };
export type Result<T> = { ok: true; next: number; value: T } | Failure;
export type Parser<T> = (source: string, at: number) => Result<T>;

export type Value = string | number | boolean | Value[];
export type Entry =
  | { kind: "field"; name: string; value: Value }
  | { kind: "section"; name: string; entries: Entry[] };
export type DocumentResult =
  | { ok: true; entries: Entry[] }
  | { ok: false; message: string };
