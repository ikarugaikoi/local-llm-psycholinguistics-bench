import type {
  Bookmark,
  BookmarkIssue,
  BookmarkResult,
  Workspace,
} from "./api.ts";
import { readKey } from "./address.ts";

interface ParsedLine {
  key: string;
  label: string;
}

function fields(line: string): ParsedLine | undefined {
  const tab = line.indexOf("\t");
  if (tab < 0) {
    return undefined;
  }
  return {
    key: line.slice(0, tab),
    label: line.slice(tab + 1),
  };
}

/** Empty lines are spacers. Each issue retains its physical line number. */
export function readBookmarks(corpus: Workspace, text: string): BookmarkResult {
  const result: BookmarkResult = {
    entries: [],
    issues: [],
  };
  const lines = text.split(/\r?\n/);

  function issue(line: number, reason: BookmarkIssue) {
    result.issues.push({ line, reason });
  }

  for (const [index, line] of lines.entries()) {
    if (line === "") continue;

    const pair = fields(line);
    if (!pair) {
      issue(index + 1, "missing tab");
      continue;
    }

    const id = readKey(pair.key);
    if (id === undefined) {
      issue(index + 1, "bad key");
      continue;
    }
    if (!corpus.get(id)) {
      issue(index + 1, "missing cue");
      continue;
    }

    result.entries.push({ id, label: pair.label });
  }
  return result;
}

/** Preserve editorial order, including repeated bookmarks. */
export function writeBookmarks(entries: readonly Bookmark[]): string {
  const lines: string[] = [];
  for (const entry of entries) {
    const key = entry.id.toString(10);
    lines.push(key + "\t" + entry.label);
  }
  return lines.join("\n");
}
