"""Cross scene and menu seeds. Only scripted positive controls, never model trials."""
import hashlib
import io
import json
import sys
from itertools import product
from pathlib import Path
from PIL import Image

from robot_binding import TASKS, ROOT, buttons, resolve, screen


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(folder, task, scene, menu):
    cls, skills, _ = TASKS[task]
    lab = cls(ROOT / '.local/autobio/autobio', scene)
    folder.mkdir()
    layout = buttons(task, menu)
    stages = []
    try:
        assert not lab.state()['native_success']
        for n, skill in enumerate(skills):
            png = screen(lab, layout, task)
            (folder / f'{n:02d}.png').write_bytes(png)
            im = Image.open(io.BytesIO(png)).convert('RGB')
            key = next(k for k, (op, _) in layout.items() if op == skill)
            x, y, r, b = layout[key][1]
            decision = dict(button=key, x=round((x+r)*500/1023), y=round((y+b)*500/639))
            named, hit = resolve(layout, decision)
            assert hit == named == key
            lab.action(layout[hit][0])
            state = lab.state()
            stages.append(dict(skill=skill, input=decision, frame=sha(png),
                               camera=sha(im.crop((0,59,696,581)).tobytes()),
                               panel=sha(im.crop((704,0,1024,640)).tobytes()),
                               qpos_after=sha(lab.expert.data.qpos.tobytes()),
                               passed=state['native_success'], sim_s=state['sim_s']))
        assert lab.sealed and state['native_success']
        record = lab.export()
        record['metadata'].update(operator='scripted-button-centers',trial_kind='development')
        (folder / 'record.json').write_text(json.dumps(record,indent=2))
        return dict(task=task,scene=scene,menu=menu,source=lab.source_hash,stages=stages)
    finally:
        lab.close()


def main(folder):
    folder.mkdir(parents=True)
    jobs = list(product(TASKS, [211,212], [211,212]))
    plan = dict(jobs=jobs,kind='scripted reference',model_requests=0,
                comparison='Compare camera and qpos at fixed scene, panel at fixed menu. Match diagonal to first baseline frames.')
    (folder/'plan.json').write_text(json.dumps(plan,indent=2))
    for task, scene, menu in jobs:
        name = f'{task}-{scene}-{menu}'
        result = run(folder/name, task, scene, menu)
        (folder/(name+'.json')).write_text(json.dumps(result,indent=2))
        print(name, 'passed', result['stages'][-1]['sim_s'], flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
