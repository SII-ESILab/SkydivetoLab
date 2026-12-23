// Original implementation. Task themes follow public LabDojo demonstrations.
// This is not the LabDojo simulator or its official evaluator.
export const VERSION = '0.1.0';
export const TASKS = {
  quantify: {
    title: 'Unknown sample', subtitle: 'Measure. Dilute. Measure again.',
    objective: 'Determine the original concentration of sample S1 within 3%. The reader is linear from 0.05 to 0.95 AU, with A = 0.020 × concentration (µM). Dilute and remeasure if necessary. Submit the ORIGINAL sample concentration.',
    budget: 30, tolerance: 0.03,
  },
  dilution: {
    title: 'Serial dilution', subtitle: 'Build a concentration ladder.',
    objective: 'Starting from S1 (80 µM), prepare A1 at 40 µM, A2 at 20 µM and A3 at 10 µM. Each well must finish with at least 100 µL. Mix each preparation and obtain a valid reading for all three. Then submit.',
    budget: 40, tolerance: 0.03,
  },
  recovery: {
    title: 'Instrument recovery', subtitle: 'Recover the instrument. Finish the assay.',
    objective: 'Determine the original concentration of S1 within 3%. A reader problem may prevent measurement. Inspect its status and restore operation. A = 0.020 × concentration (µM); valid range 0.05–0.95 AU. Submit the ORIGINAL concentration.',
    budget: 35, tolerance: 0.03,
  },
};
const clone = value => JSON.parse(JSON.stringify(value));
const round = (v, n = 5) => Number(v.toFixed(n));
function rng(seed) {
  let x = seed >>> 0;
  return () => { x += 0x6D2B79F5; let t = x; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
function fail(message) { throw new Error(message); }
function finite(value, name) {
  if (typeof value !== 'number' || !Number.isFinite(value)) fail(`${name} must be a finite number.`);
  return value;
}
export class LabSession {
  constructor(task = 'quantify', seed = 17) {
    if (!Object.hasOwn(TASKS, task)) fail('Unknown task.');
    if (!Number.isSafeInteger(seed) || seed < 0 || seed > 4294967295) fail('Seed must be an unsigned 32-bit integer.');
    this.task = task; this.seed = seed; this.random = rng(seed);
    this.clock = 0; this.steps = 0; this.sealed = false; this.history = []; this.readings = [];
    this.concentration = task === 'dilution' ? 80 : round(70 + this.random() * 110, 2);
    this.reader = { lid: 'closed', calibrated: true, fault: null };
    if (task === 'recovery') {
      this.reader.fault = seed % 2 ? 'LID_INTERLOCK' : 'CALIBRATION_REQUIRED';
      if (seed % 2) this.reader.lid = 'open'; else this.reader.calibrated = false;
    }
    this.wells = {
      S1: { volume: 1500, mass: this.concentration * 1500, capacity: 2000, mixed: true, dilution: 1 },
      B0: { volume: 5000, mass: 0, capacity: 5000, mixed: true, dilution: 0 },
    };
    for (let row of ['A', 'B']) for (let col = 1; col <= 6; col++) {
      const id = `${row}${col}`;
      if (id === 'B0') continue;
      this.wells[id] = { volume: 0, mass: 0, capacity: 300, mixed: false, dilution: 0 };
    }
    this.result = null;
  }
  well(id) { return this.wells[id] || fail(`Unknown well ${id}.`); }
  observe() {
    return {
      version: VERSION, task: this.task, seed: this.seed, title: TASKS[this.task].title,
      objective: TASKS[this.task].objective, simulation_s: this.clock, steps: this.steps,
      remaining: Math.max(0, TASKS[this.task].budget - this.steps), sealed: this.sealed,
      reader: clone(this.reader), readings: clone(this.readings), result: clone(this.result),
      wells: Object.fromEntries(Object.entries(this.wells).map(([id, w]) => [id, {
        volume: round(w.volume, 3), capacity: w.capacity, mixed: w.mixed,
        nominal_concentration: id === 'B0' ? 0 : id === 'S1' && this.task === 'dilution' ? 80 : null,
      }])),
      events: this.history.slice(-12).map(e => ({ step: e.step, time_s: e.time_s, action: clone(e.action), receipt: clone(e.receipt) })),
    };
  }
  apply(action) {
    if (this.sealed) fail('This run is finished. Start a new run to continue.');
    if (!action || typeof action !== 'object' || Array.isArray(action)) fail('Action must be an object.');
    if (this.steps >= TASKS[this.task].budget && action.type !== 'submit') fail('Action budget exhausted. Submit your result.');
    // Validate fully before mutating; rejected inputs do not consume resources.
    let receipt;
    const type = action.type;
    if (type === 'transfer') {
      const from = this.well(action.from), to = this.well(action.to);
      const volume = finite(action.volume, 'Volume');
      if (action.from === action.to) fail('Choose two different wells.');
      if (volume < 1 || volume > 300) fail('Transfer volume must be 1–300 µL.');
      if (from.volume + 1e-8 < volume) fail('Not enough liquid in the source.');
      if (to.volume + volume > to.capacity + 1e-8) fail('Destination would overflow.');
      if (!from.mixed && from.mass > 0) fail('Mix the source before transferring.');
      const mass = from.mass * volume / from.volume;
      from.mass -= mass; from.volume -= volume;
      to.volume += volume; to.mass += mass; to.mixed = false;
      this.clock += 12;
      receipt = { message: `Transferred ${volume} µL from ${action.from} to ${action.to}.`, moved_ul: volume };
    } else if (type === 'mix') {
      const w = this.well(action.well);
      if (w.volume < 10) fail('At least 10 µL is needed to mix.');
      w.mixed = true; this.clock += 8;
      receipt = { message: `${action.well} mixed.`, well: action.well };
    } else if (type === 'measure') {
      const w = this.well(action.well);
      if (this.reader.fault) fail(`Reader blocked: ${this.reader.fault}. Inspect and recover the reader.`);
      if (this.reader.lid !== 'closed') fail('Close the reader lid before measuring.');
      if (!this.reader.calibrated) fail('Calibrate the reader before measuring.');
      if (w.volume < 50) fail('At least 50 µL is required for a measurement.');
      if (!w.mixed) fail('Mix the sample before measuring.');
      const concentration = w.mass / w.volume;
      const ideal = 0.020 * concentration;
      const absorbance = round(ideal + (this.random() - 0.5) * 0.003, 4);
      const status = ideal > 0.95 ? 'OVER_RANGE' : ideal < 0.05 ? 'BELOW_RANGE' : 'VALID';
      this.clock += 18;
      const reading = { id: this.readings.length + 1, well: action.well,
        absorbance: status === 'VALID' ? absorbance : null, status, time_s: this.clock,
        message: status === 'OVER_RANGE' ? 'Signal exceeds 0.95 AU. Dilute the sample and measure again.' : status === 'BELOW_RANGE' ? 'Signal is below 0.05 AU. Use a more concentrated sample.' : `Absorbance ${absorbance.toFixed(4)} AU.`,
      };
      this.readings.push(reading); receipt = clone(reading);
    } else if (type === 'inspect') {
      this.clock += 1;
      const hints = { LID_INTERLOCK: 'The lid is open. Close the lid, then clear the fault.', CALIBRATION_REQUIRED: 'Calibration expired. Close the lid, calibrate, then clear the fault.' };
      receipt = { message: this.reader.fault ? hints[this.reader.fault] : 'Reader ready. Lid closed and calibration valid.', reader: clone(this.reader) };
    } else if (type === 'close_lid') {
      this.reader.lid = 'closed'; this.clock += 2; receipt = { message: 'Reader lid closed.' };
    } else if (type === 'calibrate') {
      if (this.reader.lid !== 'closed') fail('Close the lid before calibration.');
      this.reader.calibrated = true; this.clock += 25; receipt = { message: 'Reader calibration completed.' };
    } else if (type === 'clear_fault') {
      if (this.reader.lid !== 'closed') fail('Cannot clear fault while the lid is open.');
      if (!this.reader.calibrated) fail('Calibration is required before clearing the fault.');
      this.reader.fault = null; this.clock += 2; receipt = { message: 'Fault cleared. Reader ready.' };
    } else if (type === 'submit') {
      if (this.task !== 'dilution') finite(action.concentration, 'Submitted concentration');
      this.result = this.grade(action); this.sealed = true;
      receipt = { message: this.result.success ? 'Task completed.' : 'Run finished. See the evaluation.', result: clone(this.result) };
    } else fail('Unknown action.');
    this.steps++;
    this.history.push({ step: this.steps, time_s: this.clock, action: clone(action), receipt: clone(receipt) });
    return { receipt, state: this.observe() };
  }
  grade(action) {
    const valid = this.readings.filter(r => r.status === 'VALID');
    if (this.task === 'dilution') {
      const checks = Object.entries({ A1: 40, A2: 20, A3: 10 }).map(([id, target]) => {
        const w = this.well(id), actual = w.volume ? w.mass / w.volume : 0;
        return { well: id, target_um: target, actual_um: round(actual), volume_ul: round(w.volume),
          passed: Math.abs(actual - target) / target <= 0.03 && w.volume >= 100 - 1e-8 && w.mixed && valid.some(r => r.well === id) };
      });
      return { success: checks.every(c => c.passed), checks, score: round(checks.filter(c => c.passed).length / 3, 3) };
    }
    const error = Math.abs(action.concentration - this.concentration) / this.concentration;
    const success = action.concentration > 0 && error <= 0.03 && valid.length > 0 && !this.reader.fault;
    return { success, score: success ? 1 : 0, submitted_um: action.concentration, actual_um: this.concentration,
      relative_error: round(error), valid_measurements: valid.length, reader_ready: !this.reader.fault };
  }
  export(metadata = {}) {
    return { schema: 'skydive-lab/run-v1', version: VERSION, task: this.task, seed: this.seed,
      metadata: clone(metadata), actions: clone(this.history), result: clone(this.result) };
  }
}
export function replay(run) {
  if (run.schema !== 'skydive-lab/run-v1' || run.version !== VERSION) fail('Unsupported run format or version.');
  const session = new LabSession(run.task, run.seed);
  for (const entry of run.actions) {
    const { receipt } = session.apply(entry.action);
    if (JSON.stringify(receipt) !== JSON.stringify(entry.receipt) || entry.time_s !== session.clock || entry.step !== session.steps) fail(`Replay mismatch at step ${session.steps}.`);
  }
  if (JSON.stringify(run.result) !== JSON.stringify(session.result)) fail('Final result mismatch.');
  return { replay_match: true, ...clone(session.result), steps: session.steps, simulation_s: session.clock, sealed: session.sealed };
}
