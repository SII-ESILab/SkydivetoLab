#!/usr/bin/env python3
"""Run matched rigid-object simulations with one edited controller operation."""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np
from autobio_transfer import TransferLab

ROOT = Path(__file__).resolve().parents[1]
BASE = ('approach_tube', 'grip_tube', 'lift_tube', 'transfer_tube', 'lower_tube',
        'release_tube', 'withdraw', 'submit')
ARMS = {'lift': BASE, 'replace': BASE[:2]+('transfer_tube',)+BASE[3:],
        'omit': BASE[:2]+BASE[3:]}
SEEDS = range(1201, 1225)


def measure(lab, skill, error):
    x = lab.expert
    body = x.object.get_body_pose(x.data).pos * 1000
    cap = x.data.qpos[x.object.cap_pos_span].copy() * 1000
    target = x.tube_end_pos[:2] * 1000
    def distance(p):
        return round(float(np.linalg.norm(p[:2]-target)), 6)
    state = lab.state()
    values = np.concatenate((x.data.qpos, x.data.qvel, x.data.ctrl, x.tube_end_pos))
    return dict(skill=skill, error=error, sim_s=state['sim_s'],
                predicate=state['native_success'], submitted=state['sealed'],
                body_xy=distance(body), cap_xy=distance(cap), height=round(float(body[2]), 6),
                separation=round(float(np.linalg.norm(body-cap)), 6),
                state_sha256=hashlib.sha256(values.astype('<f8').tobytes()).hexdigest())


def run(seed, name):
    lab = TransferLab(ROOT/'.local/autobio/autobio', seed)
    try:
        events = [measure(lab, 'reset', None)]
        for skill in ARMS[name]:
            error = None
            try:
                lab.action(skill)
            except (ValueError, AttributeError, TypeError) as exc:
                error = type(exc).__name__
            events.append(measure(lab, skill, error))
        return dict(seed=seed, arm=name, source=lab.source_hash,
                    mujoco=lab.mj.__version__, events=events)
    finally:
        lab.close()
        os.chdir(ROOT)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--seed', type=int, choices=SEEDS)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    for seed in ([args.seed] if args.seed else SEEDS):
        for name in ARMS:
            dest = out / f'{seed}-{name}.json'
            if dest.exists() or (out/'STOP').exists():
                continue
            result = run(seed, name)
            tmp = dest.with_suffix('.part')
            tmp.write_text(json.dumps(result)+'\n')
            tmp.replace(dest)
            print(seed, name, result['events'][-1]['predicate'], flush=True)

