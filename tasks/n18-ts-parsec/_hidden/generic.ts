import type { Parser, Entry, DocumentResult } from "./api.ts";
import { seq, literal, many, map, choice } from "./parsec.ts";
import { entry, parseConfig } from "./config.ts";
const n = map(literal("x","x"), s=>s.length);
const composed: Parser<[number[],string]> = seq(many(choice(n,n)), literal("!","!"));
const e: Parser<Entry> = entry;
const d: (s: string) => DocumentResult = parseConfig;
