"""Paired early-stop and full-transfer controls under the original AutoBio checker."""
import argparse,hashlib,json,sys,math
from pathlib import Path
from autobio_transfer import TransferLab,SKILLS
from autobio_bridge import ROOT,COMMIT
def measure(lab):
    x=lab.expert;d=x.data;m=x.model
    p=x.object.get_body_pose(d).pos;target=x.tube_end_pos
    contacts=[]
    for c in d.contact:
        a,b=(int(m.geom_bodyid[g]) for g in c.geom)
        if x.object.cap_id in (a,b):
            other=b if a==x.object.cap_id else a
            contacts.append(m.body(other).name)
    return dict(check=bool(x.check()),sim_s=round(float(d.time),4),
        tool_command=float(d.ctrl[x.arm.gripper_id]),cap_contacts=sorted(set(contacts)),
        xy_mm=round(1000*math.dist(p[:2],target[:2]),4),height_mm=round(float(p[2])*1000,4))
def main():
    out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=True,parents=True)
    plan=dict(seeds=list(range(301,311)),checkpoints=['lower_tube','release_tube','withdraw'],
              purpose='Controller diagnostic. Sample each checkpoint on the same trajectory before and after release. No model calls.',
              commit=COMMIT,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    f=out/'plan.json'
    if not f.exists():f.write_text(json.dumps(plan,indent=2))
    assert json.loads(f.read_text())==plan
    lab=TransferLab(ROOT/'.local/autobio/autobio',plan['seeds'][0])
    try:
        for seed in plan['seeds']:
            p=out/f'{seed}.json'
            if p.exists():continue
            lab.reset(seed)
            row=dict(seed=seed,source_sha256=lab.source_hash,initial=measure(lab))
            try:
                for skill in SKILLS:
                    lab.action(skill)
                    if skill in plan['checkpoints']:row[skill]=measure(lab)
                row['final']=bool(lab.state()['native_success'])
            except Exception as error:row['error']=type(error).__name__
            p.write_text(json.dumps(row,indent=2))
            print(seed,row.get('lower_tube'),row.get('final'),flush=True)
    finally:lab.close()
if __name__=='__main__':main()
