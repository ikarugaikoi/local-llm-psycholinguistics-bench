import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {readStudy} from "../src/study.ts";
import {timeline} from "../src/timeline.ts";
import {Player} from "../src/player.ts";
const pilot = readStudy(readFileSync("studies/pilot.json","utf8"));

test("signed-off pilot list", () => {
  assert.deepEqual(timeline(pilot).map(s => s.kind === "choice" ? [s.card.id, s.block] : s.kind),
    ["pause", ["P1",0], ["A3",1], ["A5",1], ["B9",2]]);
});

test("resume is separate from a button choice", () => {
  let now = 30;
  const rows = [];
  const run = new Player(timeline(pilot), () => now, row => rows.push(row));
  run.choose(1);
  assert.equal(rows.length, 0);
  now += 5000;
  run.resume();
  run.resume();
  now += 311;
  run.choose(0);
  assert.deepEqual(rows, [{block:0,id:"P1",practice:true,button:0,correct:true,ms:311}]);
});
