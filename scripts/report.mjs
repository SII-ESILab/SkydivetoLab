import {readFile} from 'node:fs/promises';
import {summarizeRun,groupRuns} from '../dist/modules/metrics.mjs';
if(!process.argv[2]){console.error('Usage: node scripts/report.mjs run.json [more-runs.json ...]');process.exit(1);}
const runs=[],seen=new Set();
for(const file of process.argv.slice(2)){
  const run=summarizeRun(JSON.parse(await readFile(file,'utf8')));
  if(seen.has(run.run_id))throw new Error(`Duplicate run: ${run.run_id}`);
  seen.add(run.run_id);runs.push(run);
}
console.log(JSON.stringify({schema:'skydive-lab.task-summary.v1',groups:groupRuns(runs),runs},null,2));
