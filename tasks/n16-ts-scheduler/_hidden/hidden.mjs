import { createHash } from 'node:crypto';
import { readFileSync as readFixed } from 'node:fs';

for (const [path, digest] of Object.entries({
  "tsconfig.json": "022ce854898bc0d854f234d3cb23747b48f10fcd89a5a972e362bf9b0dd1b81b",
  "api.ts": "9c343fc7993853927ae0880f2e4707601ef6329952f8086803ae7f24f5511edc"
})) {
  let actual;
  try { actual = createHash('sha256').update(readFixed(path)).digest('hex'); } catch {}
  if (actual !== digest) {
    console.error('FAIL fixed file', path);
    process.exit(1);
  }
}

import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';

const compile = spawnSync('tsc', ['-p', 'hidden.config.json', '--pretty', 'false'], { encoding: 'utf8' });
if (compile.status !== 0) {
  console.error('FAIL strict compilation');
  console.error((compile.stdout + compile.stderr).trim().split('\n').slice(0, 14).join('\n'));
  process.exit(1);
}
let failures = 0;
async function test(name, run) {
  try {
    await run();
  } catch (error) {
    ++failures;
    const lines = String(error.message ?? error).split('\n');
    const detail = lines.filter(line => /^[+-] (?!actual - expected)/.test(line)).slice(0, 2);
    console.error('FAIL', name, [lines[0], ...detail].join(' ').slice(0, 220));
  }
}
function finish() {
  if (failures) process.exit(1);
  console.log('ALL PASS');
}

const { scheduler } = await import('./scheduler.ts');
const drain = () => new Promise(resolve => setImmediate(resolve));
class Clock {
  t = 0;
  serial = 0;
  timers = new Map();
  now() { return this.t; }
  after(delay, callback) {
    const id = this.serial++;
    this.timers.set(id, {at:this.t + delay, callback});
    return () => { this.timers.delete(id); };
  }
  async to(target) {
    await drain();
    let steps=0;
    while (true) {
      const next = [...this.timers].sort(([,a],[,b]) => a.at-b.at)[0];
      if (!next || next[1].at>target) break;
      if (++steps>10000) throw Error('too many timers');
      this.t = next[1].at;
      this.timers.delete(next[0]);
      next[1].callback();
      await drain();
    }
    this.t = target;
  }
}
function rig(limit=1) {
  const clock=new Clock(), log=[];
  const q=scheduler(limit,clock,e=>log.push(e.join('/')));
  function add(id, fn, opts={}) {
    q.submit({id,work:fn,priority:0,retries:0,timeout:50,backoff:1,...opts});
  }
  const end = (delay,fail=false) => new Promise((ok,no)=>clock.after(delay,()=>fail?no(Error()):ok()));
  return {clock,log,add,end};
}
const pending=()=>new Promise(()=>{});

await test('slots and ready priority', async () => {
  const {clock,log,add,end}=rig(2);
  add('a',()=>end(4));
  add('b',()=>end(2));
  add('c',()=>end(1));
  add('d',()=>end(1),{priority:2});
  await clock.to(6);
  assert.deepEqual(log,['0/a/1/start','0/b/1/start','2/b/1/ok','2/d/1/start','3/d/1/ok','3/c/1/start','4/a/1/ok','4/c/1/ok']);
});
await test('one rejection and retry', async () => {
  const {clock,log,add,end}=rig();
  add('x',n=>end(1,n===1),{backoff:3,retries:1});
  await clock.to(7);
  assert.deepEqual(log,['0/x/1/start','1/x/1/error','4/x/2/start','5/x/2/ok']);
});

await test('late settlement during retry', async () => {
  const {clock,log,add,end}=rig();
  const signals=[];
  add('old',(n,s)=>{signals.push(s);return end(n===1?8:4,n===1);},{timeout:5,retries:1,backoff:1});
  await clock.to(12);
  assert.deepEqual(log,['0/old/1/start','5/old/1/timeout','6/old/2/start','10/old/2/ok']);
  assert.deepEqual(signals.map(s=>s.aborted),[true,false]);
  assert.notEqual(signals[0],signals[1]);
  assert.equal(clock.timers.size,0);
});
await test('retry retains admission order', async () => {
  const {clock,log,add,end}=rig();
  add('old',n=>end(1,n===1),{retries:1,backoff:2});
  add('hold',()=>end(5),{priority:9});
  add('new',()=>end(1));
  await clock.to(10);
  assert.deepEqual(log,['0/old/1/start','1/old/1/error','1/hold/1/start','6/hold/1/ok','6/old/2/start','7/old/2/ok','7/new/1/start','8/new/1/ok']);
});
await test('pre-abort, ready abort and active abort', async () => {
  const {clock,log,add}=rig();
  const a=new AbortController(), b=new AbortController(), c=new AbortController();
  let running;
  a.abort();
  add('pre',pending,{signal:a.signal});
  add('active',(_,s)=>{running=s;return pending();},{signal:b.signal,retries:2});
  add('queued',pending,{signal:c.signal});
  add('take',()=>Promise.resolve());
  c.abort();
  b.abort();
  assert.equal(running.aborted,true);
  assert.deepEqual(log,['0/pre/0/cancel','0/active/1/start','0/queued/0/cancel','0/active/1/cancel','0/take/1/start']);
  await clock.to(6);
  assert.equal(log.at(-1),'0/take/1/ok');
  assert.equal(clock.timers.size,0);
});
await test('sleeping and awakened cancellation', async () => {
  const {clock,log,add,end}=rig(2);
  const a=new AbortController(), b=new AbortController();
  add('sleep',()=>end(1,true),{backoff:10,retries:2,signal:a.signal});
  add('woke',()=>end(1,true),{backoff:1,retries:2,signal:b.signal});
  add('hold1',()=>end(10));
  add('hold2',()=>end(10));
  await clock.to(3);
  a.abort(); b.abort();
  await clock.to(20);
  assert.deepEqual(log,['0/sleep/1/start','0/woke/1/start','1/sleep/1/error','1/hold1/1/start','1/woke/1/error','1/hold2/1/start','3/sleep/1/cancel','3/woke/1/cancel','11/hold1/1/ok','11/hold2/1/ok']);
});
await test('throw, exponential backoff and exhaustion', async () => {
  const {clock,log,add}=rig();
  const c=new AbortController(), signals=[];
  add('bad',(n,s)=>{signals.push(s);throw Error('offline');},{signal:c.signal,retries:3,backoff:2});
  assert.equal(log.at(-1),'0/bad/1/error');
  await clock.to(14);
  c.abort();
  assert.deepEqual(log,[0,2,6,14].flatMap((t,i)=>['start','error'].map(p=>[t,'bad',i+1,p].join('/'))));
  assert.ok(signals.every(s=>!s.aborted));
  assert.equal(clock.timers.size,0);
});
await test('deadline tie and zero delay timer', async () => {
  const {clock,log,add,end}=rig();
  add('scan',()=>end(2),{timeout:2,backoff:0,retries:1});
  add('short',()=>Promise.resolve());
  await clock.to(5);
  assert.deepEqual(log,['0/scan/1/start','2/scan/1/timeout','2/short/1/start','2/short/1/ok','2/scan/2/start','4/scan/2/timeout']);
});
await test('same-tick wakes dispatch separately', async () => {
  const {clock,log,add,end}=rig();
  add('first',n=>end(1,n===1),{retries:1,backoff:3});
  add('high',n=>end(1,n===1),{priority:7,retries:1,backoff:2});
  await clock.to(8);
  assert.deepEqual(log,['0/first/1/start','1/first/1/error','1/high/1/start','2/high/1/error','4/first/2/start','5/first/2/ok','5/high/2/start','6/high/2/ok']);
});
await test('fulfilled job ignores later abort; queues independent', async () => {
  const a=rig(), b=rig(), c=new AbortController();
  let signal;
  a.add('x',(_,s)=>{signal=s;return a.end(1);},{signal:c.signal});
  b.add('x',()=>b.end(2));
  await a.clock.to(1);
  c.abort();
  await b.clock.to(2);
  assert.equal(signal.aborted,false);
  assert.deepEqual(a.log,['0/x/1/start','1/x/1/ok']);
  assert.deepEqual(b.log,['0/x/1/start','2/x/1/ok']);
});
await test('seeded priority cohorts (80 queues)', async () => {
  let seed=502;
  const draw=n=>(seed=(Math.imul(1664525,seed)+1013904223)>>>0)%n;
  for(let round=0;round<80;round++){
    const limit=1+draw(4), {clock,log,add,end}=rig(limit);
    const rows=Array.from({length:16},(_,i)=>({i,priority:draw(9)-4,duration:1+draw(5)}));
    for(const r of rows) add(String(r.i),()=>end(r.duration),{priority:r.priority});
    // Independent service calendar: insert the initial workers, then process their predicted releases.
    const backlog=rows.slice(limit).sort((a,b)=>b.priority-a.priority || a.i-b.i);
    const active=[], want=[];
    let sequence=0;
    function start(r,t) {
      want.push([t,r.i,1,'start'].join('/'));
      active.push({r,t:t+r.duration,seq:sequence++});
    }
    rows.slice(0,limit).forEach(r=>start(r,0));
    while(active.length){
      active.sort((a,b)=>a.t-b.t||a.seq-b.seq);
      const {r,t}=active.shift();
      want.push([t,r.i,1,'ok'].join('/'));
      if(backlog.length) start(backlog.shift(),t);
    }
    await clock.to(85);
    assert.deepEqual(log,want,'cohort '+round);
  }
});
finish();
