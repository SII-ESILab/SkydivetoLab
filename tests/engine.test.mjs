import { test } from 'node:test';
import assert from 'node:assert/strict';
import { LabSession, replay } from '../dist/modules/engine.mjs';

const transfer = (s, from, to, volume) => s.apply({ type: 'transfer', from, to, volume });
const mix = (s, well) => s.apply({ type: 'mix', well });
const measure = (s, well) => s.apply({ type: 'measure', well }).receipt;
const mass = s => Object.values(s.wells).reduce((sum, w) => sum + w.mass, 0);
const volume = s => Object.values(s.wells).reduce((sum, w) => sum + w.volume, 0);

test('public observations do not expose hidden concentration or sample mass before submission', () => {
  const s = new LabSession('quantify', 7);
  const view = s.observe();
  assert.equal(view.wells.S1.nominal_concentration, null);
  assert.equal(Object.hasOwn(view.wells.S1, 'mass'), false);
  assert.equal(Object.hasOwn(view, 'concentration'), false);
  assert.equal(view.result, null);
});

test('liquid transfers conserve analyte and volume, and invalid actions are atomic', () => {
  const s = new LabSession(); const initialMass = mass(s), initialVolume = volume(s);
  transfer(s, 'S1', 'A1', 20); transfer(s, 'B0', 'A1', 180); mix(s, 'A1');
  assert.ok(Math.abs(mass(s) - initialMass) < 1e-8);
  assert.ok(Math.abs(volume(s) - initialVolume) < 1e-8);
  for (const action of [
    { type: 'transfer', from: 'S1', to: 'A1', volume: 200 },
    { type: 'transfer', from: 'S1', to: 'A1', volume: -5 },
    { type: 'transfer', from: 'S1', to: 'A1', volume: NaN },
    { type: 'transfer', from: 'S1', to: 'S1', volume: 10 },
  ]) {
    const before = JSON.stringify(s.export());
    assert.throws(() => s.apply(action));
    assert.equal(JSON.stringify(s.export()), before);
  }
});

test('unknown sample requires dilution and produces accurate estimates over 100 seeds', () => {
  for (let seed = 0; seed < 100; seed++) {
    const s = new LabSession('quantify', seed);
    assert.equal(measure(s, 'S1').status, 'OVER_RANGE');
    transfer(s, 'S1', 'A1', 20); transfer(s, 'B0', 'A1', 180);
    assert.throws(() => measure(s, 'A1'), /Mix/);
    mix(s, 'A1'); const reading = measure(s, 'A1');
    assert.equal(reading.status, 'VALID');
    s.apply({ type: 'submit', concentration: reading.absorbance / 0.020 * 10 });
    assert.equal(s.result.success, true);
    assert.equal(replay(s.export()).replay_match, true);
    assert.throws(() => mix(s, 'A1'), /finished/);
  }
});

test('serial dilution needs correct concentrations, final volumes, mixing and readings', () => {
  const s = new LabSession('dilution', 17);
  transfer(s, 'S1', 'A1', 100); transfer(s, 'B0', 'A1', 100); mix(s, 'A1');
  transfer(s, 'A1', 'A2', 100); transfer(s, 'B0', 'A2', 100); mix(s, 'A2');
  transfer(s, 'A2', 'A3', 100); transfer(s, 'B0', 'A3', 100); mix(s, 'A3');
  for (const w of ['A1', 'A2', 'A3']) measure(s, w);
  s.apply({ type: 'submit' });
  assert.equal(s.result.success, true);
  assert.equal(replay(s.export()).success, true);
});

test('both fault types block measurement until their physical prerequisites are restored', () => {
  for (const seed of [16, 17]) {
    const s = new LabSession('recovery', seed);
    assert.throws(() => measure(s, 'S1'), /blocked/);
    assert.throws(() => s.apply({ type: 'clear_fault' }));
    const inspection = s.apply({ type: 'inspect' }).receipt;
    assert.ok(inspection.reader.fault);
    s.apply({ type: 'close_lid' });
    if (!s.reader.calibrated) s.apply({ type: 'calibrate' });
    s.apply({ type: 'clear_fault' });
    transfer(s, 'S1', 'A1', 20); transfer(s, 'B0', 'A1', 180); mix(s, 'A1');
    const reading = measure(s, 'A1');
    s.apply({ type: 'submit', concentration: reading.absorbance / 0.02 * 10 });
    assert.equal(s.result.success, true);
    assert.equal(replay(s.export()).success, true);
  }
});

test('guessing without a valid measurement fails, and edited transcripts fail replay', () => {
  const s = new LabSession('quantify', 17);
  s.apply({ type: 'submit', concentration: s.concentration });
  assert.equal(s.result.success, false);
  const trace = s.export(); trace.actions[0].receipt.message = 'edited';
  assert.throws(() => replay(trace), /Replay mismatch/);
});
