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

const { literal, seq, choice, map, many } = await import('./parsec.ts');
const { entry, parseConfig } = await import('./config.ts');
const ok=(next,value)=>({ok:true,next,value});
const bad=(at,...expected)=>({ok:false,at,expected});
const field=(name,value)=>({kind:'field',name,value});
const section=(name,...entries)=>({kind:'section',name,entries});
const doc=(...entries)=>({ok:true,entries});
const err=message=>({ok:false,message});
await test('compose a pair', () => {
  const p=seq(literal('読む','verb'),map(literal('!','bang'),()=>1));
  assert.deepEqual(p(' 読む!',1),ok(4,['読む',1]));
  assert.deepEqual(p('読む?',0),bad(2,'bang'));
});
await test('reader settings', () => {
  assert.deepEqual(parseConfig('# reader\n視線 { mode = "初読"; span = -3; }'),
    doc(section('視線',field('mode','初読'),field('span',-3))));
  assert.deepEqual(parseConfig('対象 = on'),err('1:8 expected ;'));
});
finish();
