// Schematic from reviewed public actions, never original screen pixels/plans.
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {LabSession,replay} from '../dist/modules/engine-registry.mjs';
import {benchSVG} from '../dist/modules/bench.mjs';
const sha=s=>createHash('sha256').update(s).digest('hex');
const source='dist/research/serial-planning-comparison.json',bytes=await readFile(source),data=JSON.parse(bytes);
if(!data.complete||!data.publication_reviewed||data.completed_cells!==12||data.study!=='serial-planning-cli-20261219-v1')throw Error('Full reviewed comparison required');
const candidates=data.attempts.filter(r=>r.condition==='plan-act'&&r.status==='submitted').sort((a,b)=>a.attempt_id.localeCompare(b.attempt_id));
const selected=candidates[0];if(!selected||!/^\.\/records\/browser-[\w.-]+\.json$/.test(selected.record_url))throw Error('No reviewed submitted planning record');
const path='dist/'+selected.record_url.slice(2),raw=await readFile(path),record=JSON.parse(raw);replay(record);
const lab=new LabSession(record.task,record.seed);for(const event of record.actions)lab.apply(event.action);
const state=lab.observe(),actions=record.actions.length,seconds=record.actions.at(-1).time_s;
const scene=benchSVG(state,'A2').replace('<svg ','<svg x="0" y="65" width="960" height="420" ').replaceAll('role="button"','role="presentation"').replaceAll('tabindex="0"','');
const poster=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 570"><rect width="960" height="570" fill="#f6faff"/><text x="40" y="48" font-family="sans-serif" font-size="23" font-weight="bold" fill="#17364a">Planner + worker · Serial action replay</text>${scene}<text x="40" y="503" font-family="sans-serif" font-size="20" fill="#17364a">First submitted planning example · Terra / seed ${record.seed}</text><text x="40" y="539" font-family="sans-serif" font-size="16" fill="#657b8b">Public-record schematic · ${actions} actions / ${seconds} s simulated · policy waiting omitted</text></svg>`;
await writeFile('dist/media/planning-serial-replay-poster.svg',poster);
await writeFile('dist/media/planning-serial-replay.json',JSON.stringify({schema:'skydivetolab.record-replay-demo.v1',source_comparison_sha256:sha(bytes),
 source_record:path.slice(5),source_record_sha256:sha(raw),selected_attempt_id:selected.attempt_id,
 selection:'Post-hoc availability selection: earliest submitted planning trial, not the prespecified first planning cell. Earlier Sol/601 timed out before any completed response and remains unknown in the full ledger.',
 method:'Reconstruct laboratory states from reviewed public JSON using the versioned engine. Operational plans and original screen video remain private.',
 policy_waiting:'omitted',original_screen_recording:false,simulation_s:seconds,laboratory_actions:actions,poster_sha256:sha(poster)},null,2)+'\n');
console.log(JSON.stringify({selected_attempt:selected.attempt_id,actions,simulation_s:seconds,original_screen_pixels_published:false}));
