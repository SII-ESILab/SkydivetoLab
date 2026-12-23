// Dispatch each record to its original evaluator; never upgrade old records.
import {LabSession as OriginalSession,TASKS as ORIGINAL_TASKS,replay as replayOriginal} from './engine.mjs?rev=20261219h';
import {SerialSession,SERIAL_TASK,replaySerial} from './engine-serial.mjs?rev=20261219h';
import {CalibrationSession,replayCalibration} from './engine-calibration.mjs?rev=20261219h';
import {FlexSerialSession,FLEX_TASK,replayFlexSerial} from './engine-serial-flex.mjs?rev=20261219flex1';
// Calibration has its own page and fit controls; it is not an old-sandbox mode.
export const TASKS={...ORIGINAL_TASKS,dilution:{...ORIGINAL_TASKS.dilution,title:'Dilution targets v1'},serial:SERIAL_TASK,'serial-flex':FLEX_TASK};
export class LabSession {
  constructor(task='quantify',seed=17){return task==='serial-flex'?new FlexSerialSession(seed):task==='calibration'?new CalibrationSession(seed):task==='serial'?new SerialSession(seed):new OriginalSession(task,seed);}
}
export function replay(run){return run.schema==='skydive-lab/run-v4'?replayFlexSerial(run):run.schema==='skydive-lab/run-v3'?replayCalibration(run):run.schema==='skydive-lab/run-v2'?replaySerial(run):replayOriginal(run);}
