import { createHash } from 'node:crypto';
import { readFileSync as readFixed } from 'node:fs';

for (const [path, digest] of Object.entries({
  "tsconfig.json": "10901b141b6deb7de855ca2f9467fe275e3360bea998f07bce67cce8f3350d62"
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

const { sheet } = await import('./sheet.ts');
const plain = value => value === undefined ? undefined : { ...value };
await test('reading receipt', () => {
  const q = sheet({ lemma: 'text', gaze: 'count?' }).pick('lemma', '語').fill('gaze', 'ms', -1);
  assert.deepEqual(plain(q.run({lemma:'空'})), {語:'空',ms:-1});
  assert.deepEqual(plain(q.run({lemma:'空',gaze:0})), {語:'空',ms:0});
});

await test('own cells and reserved aliases', () => {
  const base = sheet({['__proto__']:'text?', constructor:'flag?'});
  const q = base.pick('__proto__','constructor').fill('constructor','__proto__',true);
  const row = Object.create({constructor:false});
  Object.defineProperty(row,'__proto__',{value:'山',enumerable:true});
  assert.deepEqual(plain(q.run(row)), {constructor:'山', ['__proto__']:true});
  assert.equal(base.require('constructor').run(row),undefined);
  assert.deepEqual(plain(q.run({})), {['__proto__']:true});
});
await test('persistent projections and fresh receipts', () => {
  const root = sheet({v:'text?', ok:'flag?'});
  const left = root.pick('v','a'), right = root.require('ok').pick('ok','b');
  const row = Object.freeze({v:'',ok:false});
  const first = left.run(row);
  first.a = 'changed';
  assert.deepEqual(plain(left.run(row)),{a:''});
  assert.deepEqual(plain(right.run(row)),{b:false});
  assert.deepEqual(plain(root.run(row)),{});
  assert.equal(right.run({}),undefined);
});
await test('seeded sheet interpreter (200 branches)', () => {
  let state = 9128;
  const draw = n => (state = (Math.imul(state,1664525)+1013904223)>>>0) % n;
  const keys = ['ms','skip','語'];
  const vals = [0,false,''];
  for (let trial=0; trial<200; trial++) {
    let plan = sheet({ms:'count?',skip:'flag?',語:'text?'});
    const row = {}, expected = {}, guarded = new Set();
    let accepted = true;
    keys.forEach((k,i) => { if(draw(5)>1) row[k]=vals[i]; });
    for(let i=0;i<9;i++) {
      const key=keys[draw(3)], op=draw(3), alias='c'+i;
      if(op===0 && !guarded.has(key)) {
        plan=plan.require(key);
        guarded.add(key);
        if(!Object.hasOwn(row,key)) accepted=false;
      } else if(op===1 && !guarded.has(key)) {
        const fallback=[-1,true,'補'][keys.indexOf(key)];
        plan=plan.fill(key,alias,fallback);
        expected[alias]=row[key] ?? fallback;
      } else {
        plan=plan.pick(key,alias);
        if(Object.hasOwn(row,key)) expected[alias]=row[key];
      }
    }
    assert.deepEqual(plain(plan.run(row)), accepted ? expected : undefined, 'branch '+trial);
  }
});
finish();
