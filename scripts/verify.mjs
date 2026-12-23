import { readFile } from 'node:fs/promises';
import { replay } from '../dist/modules/engine-registry.mjs';
const file = process.argv[2];
if (!file) { console.error('Usage: npm run verify -- path/to/run.json'); process.exitCode = 2; }
else {
  try { console.log(JSON.stringify(replay(JSON.parse(await readFile(file, 'utf8'))), null, 2)); }
  catch (e) { console.error(e.message); process.exitCode = 1; }
}
