import type {
  Cue,
  LegacyArchive,
  Query,
  Summary,
  Visit,
  Workspace,
} from "./api.ts";
import { attach, emptyState, merge, snapshot } from "./archive.ts";
import { summarize } from "./report.ts";

/** Public editing session used by the concordance browser and the archive reader. */
export class Corpus implements Workspace {
  private state = emptyState();

  put(cue: Cue): void {
    this.state.catalog.put(cue);
  }

  get(id: number): Cue | undefined {
    return this.state.catalog.get(id);
  }

  remove(id: number): boolean {
    if (!this.state.catalog.remove(id)) {
      return false;
    }
    this.state.links.forget(id);
    return true;
  }

  connect(from: number, to: number): void {
    attach(this.state, from, to);
  }

  disconnect(from: number, to: number): boolean {
    return this.state.links.remove(from, to);
  }

  near(start: number, depth: number): Visit[] {
    if (depth <= 0 || !this.state.catalog.has(start)) {
      return [];
    }
    return this.state.links.visit(start, depth);
  }

  trace(from: number, to: number): number[] | undefined {
    const catalog = this.state.catalog;
    if (!catalog.has(from) || !catalog.has(to)) {
      return undefined;
    }
    return this.state.links.trace(from, to);
  }

  report(query: Query = {}): Summary {
    return summarize(this.state.catalog, query);
  }

  load(input: LegacyArchive): void {
    this.state = merge(this.state, input);
  }

  save(): LegacyArchive {
    return snapshot(this.state);
  }
}
