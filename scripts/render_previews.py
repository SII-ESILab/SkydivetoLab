"""Render dense motion replays from actual agent command records.

These previews replay recorded commands in physics, omitting agent waiting time.
They do not replace the original screen recordings or create new agent scores.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPECS = {
    'transfer': ('prospective-tube-transfer-seed101', 'tube-transfer', 1),
    'transport': ('skydive-beaker-transport-seed17', 'beaker-transport', 1),
    'pipette': ('skydive-autobio-pipette-seed17', 'dual-arm-pipetting', 1),
    'thermal': ('skydive-autobio-thermal-seed17', 'thermal-cycler', 1.4),
    'pickup': ('skydive-direct-pick-seed17', 'bottle-pickup', 2),
}


def render(name):
    import imageio_ffmpeg
    stem, short, speed = SPECS[name]
    record_path = ROOT / 'dist/records' / (stem + '.json')
    record = json.loads(record_path.read_text())
    if record['metadata']['trial_kind'] != 'agent_trial':
        raise ValueError('Preview must refer to a real agent trial')
    raw = ROOT / '.local/rendered-previews' / (short + '-60fps.mp4')
    raw.parent.mkdir(exist_ok=True)
    if name in ('pipette', 'thermal', 'transfer'):
        from autobio_bridge import NativeLab
        from autobio_pipette import PipetteLab
        from autobio_transfer import TransferLab
        cls = PipetteLab if name == 'pipette' else TransferLab if name=='transfer' else NativeLab
        lab = cls(ROOT / '.local/autobio/autobio', record['seed'], raw, fps=60)
        if lab.source_hash != record['task_source_sha256']:
            raise ValueError('Upstream task source changed')
    else:
        from task_ports import TaskPort
        lab = TaskPort(record['task'], record['seed'], video=raw,
                       control_mode=record['control_mode'], fps=60)
        if lab.scene_hash != record['scene_sha256']:
            raise ValueError('Task scene changed')
    try:
        for event in record['history']:
            if name in ('pipette', 'thermal', 'transfer'):
                state = lab.action(event['action'])
            else:
                state = lab.action(event['action'], event.get('step_mm') or 20)
            actual = state['history'][-1]
            for key in ('action', 'before_sim_s', 'after_sim_s'):
                a, b = actual[key], event[key]
                if (abs(a-b) > 0.002 if isinstance(a, (int, float)) else a != b):
                    raise ValueError(f'Replay differs at {event["action"]}: {key}')
        passed = state.get('native_success', state.get('success'))
        if not passed or not state['sealed']:
            raise ValueError('Replay did not reproduce submitted success')
    finally:
        lab.close()
    frames = imageio_ffmpeg.read_frames(str(raw))
    info = next(frames)
    frames.close()
    # Real physics frames, with brief initial/final holds. No generated in-between imagery.
    seconds = info['duration'] / speed + 2.5
    out = ROOT / 'dist/media' / (short + '-preview.mp4')
    vf = f'setpts=(PTS-STARTPTS)/{speed},fps=60,tpad=start_duration=1:start_mode=clone:stop_duration=1.5:stop_mode=clone'
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error',
                    '-y', '-i', str(raw), '-vf', vf, '-an', '-c:v', 'libx264',
                    '-crf', '20', '-preset', 'fast', '-pix_fmt', 'yuv420p',
                    '-movflags', '+faststart', str(out)], check=True)
    poster = out.with_suffix('.jpg')
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error',
                    '-y', '-ss', str(max(1, seconds * 0.65)), '-i', str(out),
                    '-frames:v', '1', '-q:v', '2', str(poster)], check=True)
    frames = imageio_ffmpeg.read_frames(str(out)); result = next(frames); frames.close()
    if not 10 <= result['duration'] <= 20:
        raise ValueError(f'Preview duration outside 10–20s: {result["duration"]}')
    return {'id': name, 'preview': './media/' + out.name,
            'poster': './media/' + poster.name, 'source_record': './records/' + record_path.name,
            'source_record_sha256': hashlib.sha256(record_path.read_bytes()).hexdigest(),
            'render_fps': 60, 'duration_s': result['duration'], 'motion_speed': speed,
            'method': 'Physics replay of recorded Skydive commands; agent waiting omitted; start/end holds',
            'reproduced_success': True, 'sim_s': state['sim_s']}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('tasks', nargs='*', choices=list(SPECS), default=list(SPECS))
    args = p.parse_args()
    manifest_path = ROOT / 'dist/media/previews.json'
    entries = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    for name in args.tasks:
        entries[name] = render(name)
        manifest_path.write_text(json.dumps(entries, indent=2) + '\n')
        print(json.dumps(entries[name]), flush=True)
