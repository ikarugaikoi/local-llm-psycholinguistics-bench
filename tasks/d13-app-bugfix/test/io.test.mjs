import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { Journal, MemoryTape, readTape } from "../src/journal.ts";
import { exportRows } from "../src/export.ts";
import { formatMonitor } from "../src/monitor.ts";
import { loadSequence } from "../src/sequence.ts";

test("both presentations of w7 are scheduled", () => {
  const plan = loadSequence(readFileSync("pilot/list-A.tsv", "utf8"));
  assert.deepEqual(plan.filter(x => x.item === "w7").map(x => x.block), ["warm", "transfer"]);
});

test("observers cannot change the tape or cached regions", () => {
  const tape = new MemoryTape();
  const log = new Journal(tape);
  log.subscribe(row => row.regionTimes.push(999));
  const row = {
    session: "K", item: '文,"A"', block: "read", ordinal: 1, practice: false,
    kind: "reading", answer: "space", rt: 140, regionTimes: [140], correct: null,
  };
  log.append(row);
  assert.deepEqual(log.records(), [row]);
  assert.deepEqual(readTape(tape.lines.join("\n")), [row]);
  assert.match(exportRows(log.records()), /"文,""A"""/);
  assert.match(formatMonitor(log.records()), /read  1/);
});
