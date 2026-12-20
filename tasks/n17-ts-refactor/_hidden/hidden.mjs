import { createHash } from 'node:crypto';
import { readFileSync as readFixed } from 'node:fs';

for (const [path, digest] of Object.entries({
  "tsconfig.json": "8f269ba65b547f086ebd942763e28aa4fa2ab144075ae9777e237458f620b3ba",
  "api.ts": "8458b21e40d5fdfc2ba3ef36e2499059993aab2300fa1fd81320f0e968bb4593"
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

const compile = spawnSync('tsc', ['-p', 'hidden.config.json', '--pretty', 'false', '--listFiles'], { encoding: 'utf8' });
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

import { readFileSync } from 'node:fs';
import { relative, isAbsolute } from 'node:path';
await test('source policy', () => {
  const permitted=new Set(['api.ts','address.ts','archive.ts','bookmarks.ts','catalog.ts','corpus.ts','links.ts','report.ts','surface.ts']);
  for (const path of compile.stdout.trim().split(/\r?\n/)) {
    const local=relative(process.cwd(),path);
    if (!local.startsWith('../') && !isAbsolute(local)) {
      assert.ok(permitted.has(local),'unexpected project dependency '+local);
    }
  }
  for(const module of ["address","catalog","links","archive","report","corpus","bookmarks"]){
    const text=readFileSync(module+'.ts','utf8');
    assert.doesNotMatch(text,/\bany\b|\bas\s+unknown\s+as\b|@ts-(?:ignore|nocheck|expect-error)/,module+' bypass');
  }
});

const { Corpus } = await import('./corpus.ts');
const { keyOf, readKey } = await import('./address.ts');
const { readBookmarks, writeBookmarks } = await import('./bookmarks.ts');
const id=(collection, serial)=>({collection, serial});
const cue=(id,text,tags=[],kept=true)=>({id,text,tags,kept});
await test('single collection workflow', () => {
  const c=new Corpus(), a=id('news',9), b=id('news',10);
  c.put(cue(b,'図書館',['noun','noun'],false));
  c.put(cue(a,'図',['noun','short']));
  c.connect(a,b);
  assert.deepEqual(c.near(a,1),[{id:b,distance:1}]);
  assert.deepEqual(c.report({contains:'図'}),{selected:[a,b],kept:1,tags:[{tag:'noun',count:2},{tag:'short',count:1}]});
  assert.equal(keyOf(a),'news#9');
  assert.deepEqual(readKey('news#9'),a);
  assert.equal(writeBookmarks([{id:a,label:'check'}]),'news#9\tcheck');
});
await test('legacy import', () => {
  const c=new Corpus();
  c.load({version:1,collection:'会話',cues:[cue(2,'間')],links:[[2,2]]});
  const a=id('会話',2);
  assert.deepEqual(c.save(),{version:2,cues:[cue(a,'間')],links:[{from:a,to:a}]});
});

await test('key codec and malformed spellings', () => {
  for(const code of ['会#話/%','a b','0','!()~', '𠮷','__proto__','\t\n','e\u0301']){
    for(const n of [0,1,97,Number.MAX_SAFE_INTEGER]){
      const addr=id(code,n), encoded=encodeURIComponent(code)+'#'+n;
      assert.equal(keyOf(addr),encoded);
      assert.deepEqual(readKey(encoded),addr);
    }
  }
  for(const bad of ['','12','#0','a#-0','a#1.0','a#01','a#1\n','a#1e2','a#9007199254740992','a#b#0','日本#2','a%2fb#2','%41#1','%E3#0','x#','A#+2'])
    assert.equal(readKey(bad),undefined,bad);
});
await test('scoped graph identity and edits', () => {
  const c=new Corpus(), a=id('a',1), b=id('b',1), d=id('b',2), z=id('a',7);
  for(const k of [d,b,z,a]) c.put(cue(k,keyOf(k)));
  for(const [s,t] of [[a,b],[a,b],[b,d],[a,z],[z,d],[d,a],[a,a]]) c.connect({...s},{...t});
  assert.deepEqual(c.near({...a},4),[{id:z,distance:1},{id:b,distance:1},{id:d,distance:2}]);
  assert.equal(c.disconnect(b,z),false);
  assert.equal(c.disconnect(a,z),true);
  assert.equal(c.disconnect(a,z),false);
  assert.equal(c.remove({...b}),true);
  assert.equal(c.remove(b),false);
  assert.deepEqual(c.near(a,5),[]);
  assert.deepEqual(c.near(b,1),[]);
  assert.deepEqual(c.near(d,0),[]);
  assert.deepEqual(c.get(a),cue(a,'a#1'));
  assert.equal(c.get(b),undefined);
  assert.deepEqual(c.save().links,[{from:a,to:a},{from:z,to:d},{from:d,to:a}]);
});
await test('editorial chain through colliding serials', () => {
  const c=new Corpus(), [src,a,b,x,y,end]=['S','a','b','x','y','終'].map(s=>id(s,5));
  for(const k of [src,a,b,x,y,end]) c.put(cue(k,''));
  for(const [from,to] of [[src,b],[b,x],[x,end],[src,a],[a,y],[y,end],[a,src],[y,a]]) c.connect(from,to);
  const path=c.trace(src,end);
  assert.deepEqual(path,[src,a,y,end]);
  path[1].collection='changed';
  assert.deepEqual(c.trace(src,end),[src,a,y,end]);
  assert.deepEqual(c.trace(src,{...src}),[src]);
  assert.equal(c.trace(end,src),undefined);
  assert.equal(c.trace(id('missing',0),id('missing',0)),undefined);
});
await test('archive merge and rollback', () => {
  const c=new Corpus(), a=id('a',0), b=id('b',0);
  c.load({version:1,collection:'a',cues:[cue(0,'early')],links:[[0,0]]});
  c.load({version:1,collection:'b',cues:[cue(0,'other')],links:[[0,0]]});
  c.load({version:2,cues:[cue(a,'mid'),cue(a,'last')],links:[{from:b,to:a},{from:b,to:a}]});
  const snapshot=c.save();
  assert.deepEqual(snapshot,{version:2,cues:[cue(a,'last'),cue(b,'other')],links:[{from:a,to:a},{from:b,to:a},{from:b,to:b}]});
  for(const bad of [
    {version:2,cues:[cue(a,'corrupt')],links:[{from:a,to:b},{from:id('q',5),to:a}]},
    {version:1,collection:'lost',cues:[cue(0,'new')],links:[[0,1]]}
  ]){
    assert.throws(()=>c.load(bad),e=>e.message==='missing endpoint');
    assert.deepEqual(c.save(),snapshot);
  }
  assert.throws(()=>c.connect(a,id('z',4)),e=>e.message==='missing endpoint');
  const clone=new Corpus(); clone.load(snapshot);
  assert.deepEqual(clone.save(),snapshot);
});
await test('detached addresses and views', () => {
  const c=new Corpus(), a=id('x',7), b=id('x',8);
  const row=cue({...a},'前',['b','a','a']);
  c.put(row);
  row.id.collection='edited';row.tags.length=0;
  const input={version:2,cues:[cue({...b},'後')],links:[{from:{...a},to:{...b}}]};
  c.load(input);
  input.links[0].from.serial=-1; input.cues[0].id.serial=-1;
  c.report().selected[0].collection='';
  c.near(a,1)[0].id.serial=9;
  const g=c.get(a); g.id.serial=0;g.tags.push('extra');
  const saved=c.save();saved.cues[0].id.serial=0;saved.links[0].to.serial=0;
  assert.deepEqual(c.save(),{version:2,cues:[cue(a,'前',['a','b']),cue(b,'後')],links:[{from:a,to:b}]});
});
await test('bookmark diagnostics and physical lines', () => {
  const c=new Corpus(), a=id('語#',0);c.put(cue(a,'語'));
  const pair={id:a,label:' 語\t句 '};
  const text=writeBookmarks([pair,{id:a,label:''}]);
  assert.equal(text,'%E8%AA%9E%23#0\t 語\t句 \n%E8%AA%9E%23#0\t');
  assert.deepEqual(readBookmarks(c,'\r\nmalformed\r\n%xy#1\ta\r\nmissing#1\t\n'+text),
    {entries:[pair,{id:a,label:''}],issues:[{line:2,reason:'missing tab'},{line:3,reason:'bad key'},{line:4,reason:'missing cue'}]});
  assert.equal(writeBookmarks([]),'');
});
await test('collection filter intersection', () => {
  const c=new Corpus(), a=id('BCCWJ',4), b=id('BCCWJ',10);
  c.put(cue(a,'本棚',['x','語'],false));c.put(cue(b,'本屋',['語'],true));
  c.put(cue(id('CEJC',4),'本',['語'],false));
  const q={collection:'BCCWJ',tag:'語',contains:'本',kept:false};
  assert.deepEqual(c.report(q),{selected:[a],kept:0,tags:[{tag:'x',count:1},{tag:'語',count:1}]});
  assert.deepEqual(c.report({...q,contains:'木'}),{selected:[],kept:0,tags:[]});
});
await test('seeded traversal against a distance matrix', () => {
  let seed=315;
  const draw=n=>(seed=(Math.imul(1664525,seed)+1013904223)>>>0)%n;
  for(let run=0;run<35;run++){
    const c=new Corpus();
    const keys=['A','a','あ'].flatMap(code=>[1,2,10].map(n=>id(code,n)));
    keys.slice().reverse().forEach(k=>c.put(cue(k,'x')));
    const d=keys.map((_,i)=>keys.map((_,j)=>i===j?0:Infinity));
    for(let e=0;e<24;e++) {
      const i=draw(9),j=draw(9);
      c.connect({...keys[i]},{...keys[j]}); d[i][j]=Math.min(1,d[i][j]);
    }
    for(let k=0;k<9;k++) for(let i=0;i<9;i++) for(let j=0;j<9;j++) d[i][j]=Math.min(d[i][j],d[i][k]+d[k][j]);
    for(let i=0;i<9;i++){
      const depth=draw(6);
      const want=keys.map((id,j)=>({id,distance:d[i][j]})).filter(x=>x.distance>0&&x.distance<=depth).sort((a,b)=>a.distance-b.distance);
      assert.deepEqual(c.near(keys[i],depth),want,'graph '+run+' root '+i);
    }
  }
});
finish();
