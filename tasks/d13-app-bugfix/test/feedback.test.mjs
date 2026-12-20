import test from "node:test";
import assert from "node:assert/strict";
import { desk, word } from "./station.mjs";
import { Session } from "../src/session.ts";
import { Journal, MemoryTape } from "../src/journal.ts";

test("pilot 17: Continue advances without recording another choice", () => {
  const room = desk();
  const tape = new MemoryTape();
  const log = new Journal(tape);
  const run = new Session(room, log, "P17", [{ ...word, feedback: true }]);
  run.start();
  room.elapse(372);
  room.press("f");
  assert.equal(log.records().length, 1);
  room.screen().advance();
  assert.equal(log.records().length, 1);
  assert.equal(room.screen().reason, "finished");
});
