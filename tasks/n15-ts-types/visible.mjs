import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';

const compile = spawnSync('tsc', ['-p', 'visible.config.json', '--pretty', 'false'], { encoding: 'utf8' });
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
finish();
