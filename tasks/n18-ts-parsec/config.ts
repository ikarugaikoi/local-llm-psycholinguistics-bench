import type { DocumentResult, Entry, Parser } from "./api.ts";

export const entry: Parser<Entry> = () => { throw new Error("implement entry"); };
export function parseConfig(_source: string): DocumentResult {
  throw new Error("implement parseConfig");
}
