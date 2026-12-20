# Migrate concordance cue addresses

Two corpora can both have a cue numbered 7. The new `api.ts` qualifies cue numbers with their collection. The public interface has already changed. Migrate the seven implementation modules in this directory so that `Corpus`, the bookmark codec and both archive readers work under strict TypeScript. Run `node visible.mjs`. Keep `api.ts`, the config and tests intact. Use only the existing implementation files. The source check rejects the standalone word `any`, double casts through `unknown` (`as unknown as`), and `@ts-ignore`, `@ts-nocheck` or `@ts-expect-error` anywhere in those files, including comments.

## Identity and ordering

`CueId` has a nonempty Unicode collection (no unpaired surrogates) and a nonnegative safe-integer serial. Typed data inputs satisfy their declared shapes and these constraints. Compare IDs by their collection's raw UTF-16 code units (JS string order), then **numerically** by serial. Identity is the pair of values, even across different object instances. Do not normalize text.

`address.ts` exports `keyOf(id: CueId): string` and `readKey(text: string): CueId | undefined`. A canonical key is exactly `encodeURIComponent(collection) + "#" + String(serial)`. Accept only canonical keys on reading, including uppercase percent escapes and canonical unsigned decimal. Invalid text returns `undefined`. Example: `会#` and serial 10 encode as `%E4%BC%9A%23#10`.

## Editing and reading

Export `class Corpus` from `corpus.ts`, satisfying the fixed `Workspace` interface. A fresh instance is empty.

- `put` inserts or replaces a cue, preserving its links. Store unique tags sorted by JS string order. `get` returns the cue or `undefined`. `remove` deletes it and all incident links and reports whether it existed.
- Links are directed and form a set. Self-links and cross-collection links are valid. `connect` requires both ends to exist or throws `Error("missing endpoint")`. `disconnect` reports whether it removed a link.
- `near(start, depth)` lists each reachable cue except the start once, by shortest directed distance (at most `depth`), then ID order. Unknown start or nonpositive depth gives an empty list. Depth is an integer.
- `trace(from, to)` returns a shortest directed path including both endpoints. Among equal-length paths choose the lexicographically first full ID sequence using ID order. An existing cue traces to itself as a singleton. Missing endpoints and unreachable targets give `undefined`.
- `report(query = {})` intersects all supplied filters: exact collection, exact tag membership, exact kept flag, case-sensitive literal text substring. Return the selected IDs in ID order, the number of selected kept cues and tag frequencies counting each selected cue once per tag. Sort frequencies by descending count, then tag in JS string order.
- Own all stored data. Mutating input records, IDs, arrays, or any result of a public read must have no effect on the session or on later reads.

## Archives and bookmarks

`load` merges into the session. Version 1 qualifies **all** cue numbers and both endpoints with the archive's collection. Version 2 uses qualified IDs directly. First apply all cues in array order (last write wins), then add links, which may refer to existing cues. If an endpoint is missing, throw the same error as `connect` and roll back the **entire** import. `save` always emits version 2 with sorted cues and links (from ID, then to ID), preserving all collections.

Keep the functions `readBookmarks(corpus: Workspace, text: string): BookmarkResult` and `writeBookmarks(entries: readonly Bookmark[]): string` in `bookmarks.ts`. The wire format is a canonical key, a tab, and a label. Write lines in supplied order separated by LF, with no final newline. Labels may be empty or contain tabs and never contain CR/LF. Read LF or CRLF physical lines. Skip exactly empty lines. For each other line, split at the first tab, check the key, then check membership in the corpus. Collect successful entries and issues in encounter order. Report one issue per invalid line with its 1-based physical line and reason `"missing tab"`, `"bad key"` or `"missing cue"` at the first failed check. Preserve duplicate entries and label whitespace.
