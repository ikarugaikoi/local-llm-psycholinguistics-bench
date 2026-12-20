import type { Observation } from "./model.ts";

export interface BlockSummary {
  block: string;
  responses: number;
  decisions: number;
  correct: number;
  meanDecisionMs: number | null;
}

export function blockSummary(rows: readonly Observation[]): BlockSummary[] {
  const totals = new Map<string, { count: number; lexical: number; hits: number; ms: number }>();
  for (const row of rows) {
    let entry = totals.get(row.block);
    if (!entry) {
      entry = { count: 0, lexical: 0, hits: 0, ms: 0 };
      totals.set(row.block, entry);
    }
    entry.count += 1;
    if (row.kind === "lexical") {
      entry.lexical += 1;
      if (row.correct) entry.hits += 1;
      entry.ms += row.rt;
    }
  }

  return Array.from(totals, ([block, entry]) => ({
    block,
    responses: entry.count,
    decisions: entry.lexical,
    correct: entry.hits,
    meanDecisionMs: entry.lexical ? entry.ms / entry.lexical : null,
  }));
}

export function formatMonitor(rows: readonly Observation[]): string {
  return blockSummary(rows).map(block => {
    const accuracy = block.decisions
      ? Math.round(100 * block.correct / block.decisions) + "%"
      : "—";
    const latency = block.meanDecisionMs === null
      ? "—"
      : Math.round(block.meanDecisionMs) + " ms";
    return [block.block, block.responses, accuracy, latency].join("  ");
  }).join("\n");
}
