import type { Cue } from "./api.ts";
import { compareId, compareText } from "./address.ts";

/** Tags are set-valued in storage. The display order is shared by all views. */
function sortedTags(tags: readonly string[]): string[] {
  const unique = new Set<string>();
  for (const tag of tags) {
    unique.add(tag);
  }
  return Array.from(unique).sort(compareText);
}

function copyCue(cue: Cue): Cue {
  return {
    id: cue.id,
    text: cue.text,
    kept: cue.kept,
    tags: [...cue.tags],
  };
}

function prepare(cue: Cue): Cue {
  return {
    id: cue.id,
    text: cue.text,
    kept: cue.kept,
    tags: sortedTags(cue.tags),
  };
}

/** Owns the authoritative row values. Callers get detached records. */
export class Catalog {
  private rows = new Map<number, Cue>();

  put(cue: Cue): void {
    const stored = prepare(cue);
    this.rows.set(stored.id, stored);
  }

  has(id: number): boolean {
    return this.rows.has(id);
  }

  get(id: number): Cue | undefined {
    const row = this.rows.get(id);
    if (row === undefined) {
      return undefined;
    }
    return copyCue(row);
  }

  remove(id: number): boolean {
    return this.rows.delete(id);
  }

  ordered(): Cue[] {
    const rows = Array.from(this.rows.values());
    rows.sort((left, right) => compareId(left.id, right.id));
    return rows.map(copyCue);
  }

  clone(): Catalog {
    const result = new Catalog();
    for (const cue of this.rows.values()) {
      result.put(cue);
    }
    return result;
  }
}
