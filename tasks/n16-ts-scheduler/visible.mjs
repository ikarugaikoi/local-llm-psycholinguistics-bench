import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';

const compile = spawnSync('tsc', ['-p', 'tsconfig.json', '--pretty', 'false'], { encoding: 'utf8' });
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
finish();
