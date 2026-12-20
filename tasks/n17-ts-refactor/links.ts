import type { Link, Visit } from "./api.ts";
import { compareId } from "./address.ts";

interface Neighbors {
  source: number;
  targets: Map<number, number>;
}

/** Directed links, including self-links. Empty adjacency lists are discarded. */
export class Links {
  private outgoing = new Map<number, Neighbors>();

  add(from: number, to: number): void {
    const source = from;
    let row = this.outgoing.get(source);
    if (!row) {
      row = { source: from, targets: new Map() };
      this.outgoing.set(source, row);
    }
    row.targets.set(to, to);
  }

  remove(from: number, to: number): boolean {
    const source = from;
    const row = this.outgoing.get(source);
    if (!row) return false;

    const removed = row.targets.delete(to);
    if (!row.targets.size) {
      this.outgoing.delete(source);
    }
    return removed;
  }

  forget(id: number): void {
    const key = id;
    this.outgoing.delete(key);
    for (const [source, row] of this.outgoing) {
      row.targets.delete(key);
      if (!row.targets.size) {
        this.outgoing.delete(source);
      }
    }
  }

  private neighbors(id: number): number[] {
    const row = this.outgoing.get(id);
    if (!row) {
      return [];
    }
    return [...row.targets.values()];
  }

  visit(start: number, depth: number): Visit[] {
    const seen = new Set([start]);
    let frontier = [start];
    const visits: Visit[] = [];
    for (let distance = 1; distance <= depth && frontier.length; distance++) {
      const next: number[] = [];
      for (const source of frontier) {
        for (const target of this.neighbors(source)) {
          const key = target;
          if (seen.has(key)) continue;
          seen.add(key);
          next.push(target);
        }
      }
      next.sort(compareId);
      for (const id of next) {
        visits.push({ id: id, distance });
      }
      frontier = next;
    }
    return visits;
  }

  /** Recover a shortest editorial chain without copying whole paths at every fork. */
  trace(from: number, to: number): number[] | undefined {
    const first = from;
    const last = to;
    const parent = new Map<number, number>();
    const seen = new Set([first]);
    const queue = [from];

    for (let head = 0; head < queue.length; head++) {
      const current = queue[head];
      if (current === last) {
        const reversed = [current];
        let cursor = current;
        while (cursor !== first) {
          cursor = parent.get(cursor)!;
          reversed.push(cursor);
        }
        return reversed.reverse();
      }

      const neighbors = this.neighbors(current);
      neighbors.sort(compareId);
      for (const neighbor of neighbors) {
        const key = neighbor;
        if (seen.has(key)) continue;
        seen.add(key);
        parent.set(key, current);
        queue.push(neighbor);
      }
    }
    return undefined;
  }

  ordered(): Link[] {
    const links: Link[] = [];
    for (const row of this.outgoing.values()) {
      for (const target of row.targets.values()) {
        links.push({ from: row.source, to: target });
      }
    }
    links.sort((a, b) => compareId(a.from, b.from) || compareId(a.to, b.to));
    return links;
  }

  clone(): Links {
    const result = new Links();
    for (const link of this.ordered()) {
      result.add(link.from, link.to);
    }
    return result;
  }
}
