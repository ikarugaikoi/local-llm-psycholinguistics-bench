import { Corpus } from "./corpus.ts";
import { keyOf, readKey } from "./address.ts";
import { readBookmarks, writeBookmarks } from "./bookmarks.ts";
import type { CueId, Workspace, Archive, Bookmark, BookmarkResult } from "./api.ts";
const w: Workspace = new Corpus();
const archive: Archive = new Corpus().save();
const reader: (s: string) => CueId | undefined = readKey;
const writer: (id: CueId) => string = keyOf;
const bookmarks: (w: Workspace, text: string) => BookmarkResult = readBookmarks;
const format: (xs: readonly Bookmark[]) => string = writeBookmarks;
// @ts-expect-error old numeric IDs must be rejected by the concrete facade
new Corpus().get(3);
// @ts-expect-error old numeric IDs must be rejected by the codec
keyOf(1);
