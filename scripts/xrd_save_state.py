"""Declared secondary XRD save-state diagnostic for future comparisons.

Reads exported simulator snapshots, never changes an original task score. This
is a simulator consistency proxy, not independent diffraction-pattern validity.
"""
import math

VERSION = 'xrd-save-configuration-v1'
COMMIT = '1ce7e1bf49f8947d2b91142e573ce6ca653aea63'
BOOLS = {'doors_open':False, 'standby_on':True,
         'power_ready':True, 'scanning':False, 'save_enabled':True,
         'angle_range_valid':True, 'step_configured':True, 'scan_rate_configured':True}
NUMBERS = ('start_angle', 'end_angle', 'step_val', 'steptime_val')


def save_state(record):
    result = {'metric':VERSION, 'observed_save_event':None, 'consistent_save_state':None,
              'unknown_fields':[], 'failed_conditions':[], 'snapshot':None,
              'scope':'Power, doors and scan-configuration proxy at last recorded S8 event; not independent scientific output validation or a specimen-selection check',
              'specimen_flag_limit':'The upstream specimen_selected flag treats valid specimen index 0 as unselected; it is recorded but excluded from this proxy.'}
    if record is None:
        result['unknown_fields'] = ['submitted_record']; return result
    if (record.get('schema') != 'skydive-lab.instrument-run.v1' or record.get('task_id') != 'xrd-scan'
            or record.get('upstream_commit') != COMMIT):
        raise ValueError('Unsupported XRD task record')
    steps = record.get('upstream', {}).get('steps')
    if not isinstance(steps, list):
        result['unknown_fields'] = ['upstream.steps']; return result
    saves = [s for s in steps if s.get('subtask_id') == 'S8']
    result['observed_save_event'] = bool(saves)
    if not saves:
        result.update(consistent_save_state=False, failed_conditions=['no_recorded_save_event']); return result
    last = saves[-1]; snapshot = last.get('state_snapshot')
    if not isinstance(snapshot, dict):
        result['unknown_fields'] = ['state_snapshot']; return result
    values = {k:snapshot.get(k) for k in ['specimen_selected']+list(BOOLS)+list(NUMBERS)}
    result['snapshot'] = values
    tests = {'hit_expected_target':last.get('hit_expected_target')}
    for key, expected in BOOLS.items():
        value = values[key]
        tests[key] = (value is expected) if type(value) is bool else None
    numeric = all(type(values[k]) in (int,float) and math.isfinite(values[k]) for k in NUMBERS)
    if numeric:
        tests.update(numeric_angle_range=(values['start_angle'] >= 5 and values['end_angle'] <= 110
                                         and values['start_angle'] < values['end_angle']-5),
                     positive_step=values['step_val'] > 0, positive_scan_time=values['steptime_val'] > 0)
    else:
        result['unknown_fields'] += [k for k in NUMBERS if type(values[k]) not in (int,float)
                                     or not math.isfinite(values[k])]
    for key, value in tests.items():
        if type(value) is not bool: result['unknown_fields'].append(key)
        elif value is False: result['failed_conditions'].append(key)
    result['consistent_save_state'] = (False if result['failed_conditions'] else
                                       None if result['unknown_fields'] else True)
    return result
