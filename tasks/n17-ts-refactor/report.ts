import type { Cue, Query, Summary, TagCount } from "./api.ts";
import { compareText } from "./address.ts";
import type { Catalog } from "./catalog.ts";

function matches(cue: Cue, query: Query): boolean {
  if (query.kept !== undefined && cue.kept !== query.kept) {
    return false;
  }
  if (query.tag !== undefined && !cue.tags.includes(query.tag)) {
    return false;
  }
  if (query.contains !== undefined && !cue.text.includes(query.contains)) {
    return false;
  }
  return true;
}

function tally(rows: Cue[]): TagCount[] {
  const counts = new Map<string, number>();
  for (const row of rows) {
    for (const tag of row.tags) {
      counts.set(tag, (counts.get(tag) ?? 0) + 1);
    }
  }

  const ranks: TagCount[] = [];
  for (const [tag, count] of counts) {
    ranks.push({ tag, count });
  }
  ranks.sort((left, right) => {
    if (left.count !== right.count) {
      return right.count - left.count;
    }
    return compareText(left.tag, right.tag);
  });
  return ranks;
}

export function summarize(catalog: Catalog, query: Query): Summary {
  const rows = catalog.ordered().filter(cue => matches(cue, query));
  let kept = 0;
  for (const cue of rows) {
    if (cue.kept) kept += 1;
  }
  return {
    selected: rows.map(cue => cue.id),
    kept,
    tags: tally(rows),
  };
}
