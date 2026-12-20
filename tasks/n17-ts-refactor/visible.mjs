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
finish();
