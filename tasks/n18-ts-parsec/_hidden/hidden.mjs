import { createHash } from 'node:crypto';
import { readFileSync as readFixed } from 'node:fs';

for (const [path, digest] of Object.entries({
  "tsconfig.json": "ef940650d6b357eab2eb8e2df174e1d0e7ab7eae37af3b7e4bf901fce281da60",
  "api.ts": "765a874f7520a1ec995dbda2683d68ba40529ea7413095cfbd09c5617924173f"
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

await test('choice merges only farthest ties', () => {
  const a=literal('kyo','syllable'), b=literal('kya','mora');
  const p=choice(literal('na','short'),a,b,b,literal('ko','near'));
  assert.deepEqual(p('→kyu',1),bad(3,'mora','syllable'));
  assert.deepEqual(choice(a,literal('k','prefix'))('kyu',0),ok(1,'k'));
  assert.deepEqual(choice(literal('k','x'),a)('kyo',0),ok(1,'k'));
  assert.deepEqual(choice()('xyz',2),bad(2));
  assert.deepEqual(choice(literal('a','near'),literal('xyz','far'))('xy!',0),bad(2,'far'));
});
await test('repetition and mapping boundaries', () => {
  const pair=literal('ab','pair');
  assert.deepEqual(many(pair)('xabab.',1),ok(5,['ab','ab']));
  assert.deepEqual(many(pair)('xaba.',1),bad(4,'pair'));
  assert.deepEqual(many(literal('','empty'))('x',1),ok(1,[]));
  const zeroAfterOne=(s,i)=>s[i]==='a'?ok(i+1,'a'):ok(i,'empty');
  assert.deepEqual(many(zeroAfterOne)('ab',0),ok(1,['a']));
  let calls=0;
  const fail=()=>bad(3,'x');
  assert.deepEqual(map(fail,()=>++calls)('',0),bad(3,'x'));
  assert.deepEqual(seq(fail,()=>{calls++;return ok(0,0);})('',0),bad(3,'x'));
  assert.equal(calls,0);
  assert.deepEqual(literal('𠮷野','key')('𠮷',0),bad(2,'key'));
});
await test('composable entry and duplicate names', () => {
  const source='@ # note\r\n𠮷_2 { e\u0301 = [on, [], [off, -00]]; }\t# keep\nx=0;';
  const stop=source.indexOf('}')+1;
  assert.deepEqual(entry(source,1),ok(stop,section('𠮷_2',field('e\u0301',[true,[],[false,-0]]))));
  assert.deepEqual(parseConfig(' \t\r\n#end'),doc());
  assert.deepEqual(parseConfig('x{}x{}x="a#b\\n\\t\\"\\\\";'),
    doc(section('x'),section('x'),field('x','a#b\n\t"\\')));
  assert.deepEqual(parseConfig('a=[ # gap\r\n  ];b=007;'),doc(field('a',[]),field('b',7)));
  assert.deepEqual(entry('   # gap\n',0),bad(9,'name'));
});
await test('entry as a combinator operand', () => {
  const labeled=map(entry, item=>item.name);
  const p=seq(labeled,seq(literal('|','separator'),labeled));
  assert.deepEqual(p('@ x=1;|#next\n語{}!',1),ok(16,['x',['|','語']]));
  assert.deepEqual(p('@ x=1;?語{}',1),bad(6,'separator'));
});
await test('grammar expectation sets', () => {
  const V='[ | integer | off | on | string', first='[ | ] | integer | off | on | string';
  const cases=[
    ['}','1:1 expected name'],['2a=0;','1:1 expected name'],['a?','1:2 expected = | {'],
    ['a=', '1:3 expected '+V],['x=on2;','1:3 expected '+V],['a=+1;','1:3 expected '+V],
    ['a=[','1:4 expected '+first],['x=[-];','1:5 expected digit'],['a=[off,];','1:8 expected '+V],
    ['a=[off off];','1:8 expected , | ]'],['a=[[]','1:6 expected , | ]'],
    ['a{','1:3 expected name | }'],['a{=','1:3 expected name | }'],['a{x','1:4 expected = | {'],
    ['a{};','1:4 expected name'],['a="x\\q";','1:6 expected escape'],['a="x\\','1:6 expected escape'],
    ['a="x\r\n";','1:5 expected quote'],['a="','1:4 expected quote'],['x=123z;','1:6 expected ;'],
    ['a=[on# end','1:11 expected , | ]'],['a=off_\u0301;','1:3 expected '+V],
  ];
  for(const [src,msg] of cases) assert.deepEqual(parseConfig(src),err(msg),JSON.stringify(src));
});
await test('name and trivia boundaries', () => {
  assert.deepEqual(parseConfig('　語=1;'),err('1:1 expected name'));
  assert.deepEqual(parseConfig('語\u00a0=1;'),err('1:2 expected = | {'));
  assert.deepEqual(parseConfig('\u0301a=0;'),err('1:1 expected name'));
  assert.deepEqual(parseConfig('x="raw\ttab\u2028";'),doc(field('x','raw\ttab\u2028')));
  assert.deepEqual(parseConfig('語 { x = 2; # }'),err('1:15 expected name | }'));
});
await test('scalar columns and newline forms', () => {
  for(const newline of ['\r','\n','\r\n']){
    assert.deepEqual(parseConfig('行 {# comment'+newline+'\t𠮷 = "👁" ?'),err('2:10 expected ;'));
    assert.deepEqual(parseConfig('行 {# comment'+newline+'  e\u0301=?'),err('2:6 expected [ | integer | off | on | string'));
  }
});
await test('seeded grammar trees and damaged suffixes (160 documents)', () => {
  let state=901;
  const draw=n=>(state=(Math.imul(state,1664525)+1013904223)>>>0)%n;
  const pick=xs=>xs[draw(xs.length)];
  const gap=()=>pick(['','\t',' # x\r\n','\n',' ']);
  function sampleValue(depth) {
    if(depth && draw(4)===1){
      const kids=Array.from({length:draw(4)},()=>sampleValue(depth-1));
      return ['['+gap()+kids.map(k=>k[0]).join(gap()+','+gap())+gap()+']',kids.map(k=>k[1])];
    }
    const v=pick([true,false,draw(41)-20,'a#"\t\\\n','𠮷', '']);
    return [v===true?'on':v===false?'off':JSON.stringify(v),v];
  }
  function sample(depth){
    const name=pick(['読','試行2','a','on','_','𠮷','e\u0301']);
    if(depth && draw(5)<2){
      const kids=Array.from({length:draw(4)},()=>sample(depth-1));
      return [name+gap()+'{'+gap()+kids.map(k=>k[0]).join(gap())+gap()+'}',section(name,...kids.map(k=>k[1]))];
    }
    const [s,v]=sampleValue(3);
    return [name+gap()+'='+gap()+s+gap()+';',field(name,v)];
  }
  for(let i=0;i<160;i++){
    const kids=Array.from({length:1+draw(4)},()=>sample(3));
    const src=gap()+kids.map(k=>k[0]).join(gap())+gap();
    assert.deepEqual(parseConfig(src),doc(...kids.map(k=>k[1])),'tree '+i);
    const tail=src+'\r\n追記 = [on, ';
    const line=tail.match(/\r\n|[\r\n]/g).length+1;
    assert.deepEqual(parseConfig(tail+']'),err(line+':11 expected [ | integer | off | on | string'),'suffix '+i);
  }
});
finish();
