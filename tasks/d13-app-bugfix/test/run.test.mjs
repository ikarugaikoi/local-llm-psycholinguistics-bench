import test from "node:test";
import assert from "node:assert/strict";
import { Session } from "../src/session.ts";
import { desk, word } from "./station.mjs";

test("decision latencies start at the displayed word", () => {
  const room = desk();
  const rows = [];
  new Session(room, { append: v => rows.push(v) }, "A", [word]).start();
  room.elapse(33);
  room.press("space");
  room.elapse(10);
  room.press("j");
  assert.equal(rows[0].rt, 43);
  assert.equal(rows[0].correct, false);
  assert.deepEqual(room.screen(), { kind: "closed", reason: "finished" });
});

test("individual reading-region times survive the export", () => {
  const room = desk();
  const rows = [];
  const sentence = { ...word, kind: "reading", regions: ["開く", "とき"] };
  new Session(room, { append: v => rows.push(v) }, "B", [sentence]).start();
  room.elapse(80);
  room.press("space");
  room.elapse(105);
  room.press("space");
  assert.deepEqual(rows[0].regionTimes, [80, 105]);
  assert.equal(rows[0].rt, 185);
  assert.equal(rows[0].correct, null);
});

test("stopping a decision before a response leaves no row", () => {
  const room = desk();
  const rows = [];
  const session = new Session(room, { append: v => rows.push(v) }, "C", [word]);
  session.start();
  session.stop();
  room.press("j");
  assert.equal(rows.length, 0);
});
