import assert from "node:assert/strict";
import { Session } from "./src/session.ts";
import { Journal, MemoryTape, readTape } from "./src/journal.ts";
import { blockSummary } from "./src/monitor.ts";
import { exportRows } from "./src/export.ts";

function setup(trials, wireOnly = false) {
  const tape = new MemoryTape();
  const log = new Journal(tape);
  const accepted = [];
  const watcher = row => accepted.push(structuredClone(row));
  log.subscribe(watcher);
  let screen;
  let now = 100;
  const keys = new Set();
  const station = {
    now: () => now,
    show: data => { screen = data; },
    listen: fn => { keys.add(fn); return () => keys.delete(fn); },
  };
  const run = new Session(station, wireOnly ? {append: watcher} : log, "session", trials);
  run.start();
  return {
    press: k => { for (const f of [...keys]) f(k); },
    elapse: d => { now += d; },
    screen: () => screen, run, log, tape, accepted,
  };
}

const word = {kind:"lexical", item:"same", practice:false, block:"transfer",
              word:"つむぎ", expected:"j", feedback:true};
const reading = {kind:"reading", item:"same", practice:false, block:"transfer", regions:["波","打つ"]};

function interrupted() {
  for (const key of ["f", "j"]) {
    const x = setup([word]);
    x.press("space");
    x.elapse(167);
    x.press(key);
    assert.equal(x.screen().kind, "feedback");
    assert.equal(x.screen().correct, key === "j");
    assert.equal(x.tape.lines.length, 1);
    const resume = x.screen().advance;
    x.run.stop();
    x.elapse(510);
    x.press("space");
    resume();
    assert.equal(x.screen().reason, "stopped");
    assert.deepEqual(readTape(x.tape.lines.join("\n")), [{
      session:"session", ordinal:1, block:"transfer", item:"same", practice:false,
      kind:"lexical", answer:key, correct:key === "j", rt:167, regionTimes:[],
    }]);
  }
}

function sequence(wireOnly) {
  const trials = Array.from({length:42}, (_, i) =>
    i % 4 === 2 ? reading : { ...word, practice:i < 4, feedback:i % 4 !== 3 });
  const x = setup(trials, wireOnly);
  const expected = [];
  let previousContinue;
  for (const [i, trial] of trials.entries()) {
    const base = {session:"session", ordinal:i + 1, kind:trial.kind, item:trial.item,
                  block:trial.block, practice:trial.practice};
    previousContinue?.();
    if (trial.kind === "reading") {
      for (const ms of [60, 70]) { x.elapse(ms); x.press("space"); }
      expected.push({...base, answer:"space", correct:null, rt:130, regionTimes:[60,70]});
    } else {
      const answer = i % 3 ? "j" : "f";
      x.elapse(103+i);
      x.press(answer);
      expected.push({...base, answer, rt:103+i, correct:answer === "j", regionTimes:[]});
      if (trial.feedback) {
        assert.deepEqual(x.accepted, expected);
        assert.equal(x.screen().kind, "feedback");
        previousContinue = x.screen().advance;
        x.elapse(3000);
        x.press("j");
        if (i % 2) x.press("space"); else previousContinue();
      }
    }
    assert.deepEqual(x.accepted, expected);
  }
  assert.equal(x.screen().reason, "finished");
  if (!wireOnly) {
    assert.deepEqual(readTape(x.tape.lines.join("\n")), expected);
    assert.deepEqual(x.log.records(), expected);
    assert.equal(blockSummary(x.log.records())[0].responses, expected.length);
    assert.equal(exportRows(x.log.records()).trimEnd().split("\r\n").length, expected.length + 1);
  }
}

const mode = process.argv[2];
if (mode === "interrupted") interrupted();
else if (mode === "delivery") sequence(true);
else if (mode === "consumers") sequence(false);
else throw new Error("unknown probe");
