import { snapshot } from "./model.ts";
import type { Observation, SessionLog } from "./model.ts";

export interface Tape {
  write(line: string): void;
}

export class MemoryTape implements Tape {
  lines: string[] = [];
  write(line: string) {
    this.lines.push(line);
  }
}

export class BrowserTape implements Tape {
  private store: Storage;
  private name: string;

  constructor(store: Storage, session: string) {
    this.store = store;
    this.name = "booth/" + session;
  }

  write(line: string) {
    const current = this.store.getItem(this.name) ?? "";
    this.store.setItem(this.name, current + line + "\n");
  }
}

// The acquisition tape is an append stream. A monitor may tail it while the
// participant is still in the booth. The monitor has no write-back channel.
export class Journal implements SessionLog {
  private tape: Tape;
  private cache: Observation[] = [];
  private watchers = new Set<(row: Observation) => void>();

  constructor(tape: Tape) {
    this.tape = tape;
  }

  append(row: Observation) {
    const value = snapshot(row);
    this.tape.write(JSON.stringify(value));
    this.cache.push(value);
    for (const watcher of this.watchers) {
      watcher(snapshot(value));
    }
  }

  subscribe(watcher: (row: Observation) => void): () => void {
    this.watchers.add(watcher);
    return () => { this.watchers.delete(watcher); };
  }

  records(): Observation[] {
    return this.cache.map(snapshot);
  }
}

export function readTape(raw: string): Observation[] {
  const rows: Observation[] = [];
  for (const line of raw.split(/\r?\n/)) {
    if (!line.trim()) continue;
    rows.push(JSON.parse(line) as Observation);
  }
  return rows;
}
