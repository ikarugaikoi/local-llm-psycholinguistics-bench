import assert from "node:assert/strict";
import {readStudy} from "./src/study.ts";
import {timeline,messages} from "./src/timeline.ts";
import {Player} from "./src/player.ts";

function spec(n, practice, groups) {
  const card = (i, b) => ({id:"c"+(i%3),cue:b+"-"+i,choices:["左","右"],key:i%2});
  const make = (size, b) => Array.from({length:size}, (_,i) => card(i,b));
  return {label:"probe", breakEvery:n, practice:make(practice,"P"),
          blocks:groups.map((size,b) => make(size,b))};
}

function replay(n, p, groups) {
  const raw = spec(n, p, groups);
  const rows = [];
  let tick = 0;
  const run = new Player(timeline(readStudy(JSON.stringify(raw))), () => tick, r => rows.push(r));
  function pause(text) {
    assert.deepEqual(run.current(), {kind:"pause",text});
    const count = rows.length;
    tick += 4000;
    run.choose(0);
    assert.equal(rows.length, count);
    run.resume();
  }
  pause(messages.welcome);
  const total = groups.reduce((a,b) => a+b,0);
  let count = 0;
  const expected = [];
  for (const [block,cards] of [raw.practice,...raw.blocks].entries()) {
    for (const card of cards) {
      assert.deepEqual(run.current(), {kind:"choice",card,block,practice:block === 0});
      tick += 240;
      run.choose(0);
      expected.push({block,id:card.id,practice:block === 0,button:0,correct:card.key === 0,ms:240});
      if (block && ++count < total && n && count % n === 0) pause(messages.rest);
    }
  }
  assert.equal(run.current(), undefined);
  assert.deepEqual(rows, expected);
}

if (process.argv[2] === "validation") {
  for (const n of [-1,1.5,"2",false,null]) {
    assert.throws(() => timeline(readStudy(JSON.stringify(spec(n,0,[2])))));
  }
} else {
  for (const n of [undefined,0,1,2,3,7]) {
    for (const blocks of [[],[0],[2,0,1],[1,3,0,2],[7],[0,4,0]]) replay(n,3,blocks);
  }
}
