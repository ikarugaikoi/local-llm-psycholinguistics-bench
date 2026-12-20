import test from "node:test";
import assert from "node:assert/strict";
import {sessionNames,reopen} from "../src/archive.ts";

function storage(entries) {
  const map = new Map(entries);
  return {
    length: map.size,
    key: i => Array.from(map.keys())[i] ?? null,
    getItem: name => map.get(name) ?? null,
  };
}

test("the archive ignores data written by other pages on the booth", () => {
  const store = storage([["booth/z",""],["displayLanguage","ja"],["booth/a",""]]);
  assert.deepEqual(sessionNames(store), ["a","z"]);
  assert.deepEqual(reopen(store,"a"), []);
  assert.throws(() => reopen(store,"missing"), /missing/);
});

test("reopening an archive preserves the observations as collected", () => {
  const first = {session:"S",block:"warm",item:"A",ordinal:1,answer:"f",correct:true,
    kind:"lexical",practice:true,rt:90,regionTimes:[]};
  const second = {...first,block:"test",ordinal:2,practice:false,rt:140};
  const rows = [first, first, second];
  const store = storage([["booth/S", rows.map(r => JSON.stringify(r)).join("\n") + "\n"]]);
  assert.deepEqual(reopen(store,"S"), rows);
});
