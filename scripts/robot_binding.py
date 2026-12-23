"""Evaluate a controlled change to action binding on live MuJoCo tasks."""
import os,sys,json,time,hashlib,random,base64,io,subprocess
from pathlib import Path
os.environ['MUJOCO_GL']='egl'
from PIL import Image, ImageDraw,ImageFont
from screen_matrix import parameters,MODELS,GEMINI,ROOT,digest
from configure_eval_api import load_provider
from eval_model_api import request_json,ProviderError
import autobio_transfer as transfer,autobio_unscrew as unscrew

TASKS={'transfer':(transfer.TransferLab,transfer.SKILLS,'Move the tube from the left rack to the right rack, release it and withdraw.'),
       'unscrew':(unscrew.UnscrewLab,unscrew.SKILLS,'Use the two arms to lift the tube, support the body and remove its cap.')}
SEEDS=[211,212]
LIMIT=14
def buttons(task,seed):
    labels=list(TASKS[task][1])
    random.Random(seed).shuffle(labels)
    return {chr(65+i):(skill,(711,40+i*66,1007,97+i*66)) for i,skill in enumerate(labels)}
def screen(lab,layout,task):
    # Draw the panel into the framebuffer. Only the camera image and buttons are observable.
    frame=lab.render()
    im=Image.new('RGB',(1024,640),'#112b40')
    im.paste(Image.fromarray(frame).resize((696,522),Image.Resampling.LANCZOS),(0,59))
    d=ImageDraw.Draw(im)
    font=ImageFont.truetype('DejaVuSans.ttf',21)
    bold=ImageFont.truetype('DejaVuSans-Bold.ttf',19)
    d.text((19,18),'SkydivetoLab    /    '+('Rack transfer' if task=='transfer' else 'Cap removal'),font=bold,fill='white')
    d.text((19,600),'AutoBio    /    Simulation camera',font=bold,fill='#afd6da')
    for letter,(skill,box) in layout.items():
        l,t,r,b=box
        d.rectangle(box,fill='#e9f4f7')
        d.rectangle((l,t,l+46,b),fill='#147782')
        d.text((l+15,t+16),letter,font=bold,fill='white')
        d.text((l+58,t+15),skill.replace('_',' ').capitalize(),font=font,fill='#0a2030')
    data=io.BytesIO()
    im.save(data,format='PNG')
    return data.getvalue()
def resolve(layout,a):
    label=a.get('button')
    if label not in layout or any(type(a.get(k))!=int or not 0<=a[k]<=1000 for k in ('x','y')):raise ValueError
    x,y=round(a['x']*1023/1000),round(a['y']*639/1000)
    hit=next((k for k,(_, (l,t,r,b)) in layout.items() if l<=x<=r and t<=y<=b),None)
    return label,hit
def params(model):
    spec=parameters(model)
    if model==GEMINI:
        spec['response_format']['json_schema']['schema']=dict(type='object',properties=dict(button=dict(type='string'),x=dict(type='integer'),y=dict(type='integer')),required=['button','x','y'],additionalProperties=False)
    return spec
prompt="""Control the simulated robot from the current image. Choose a single visible button per turn. Include both the exact uppercase letter on that button and its center point. Return only a JSON object with keys "button" (single letter), "x" (integer), "y" (integer). Coordinates from 0 to 1000 on each axis, top left (0,0), bottom right (1000,1000). Both fields must indicate the same button. Feedback lists actual operations. Use Submit once finished, or to stop if stuck."""
def run(d,j,control=False):
    task,model,seed,method=[j[k] for k in ('task','model','seed','method')]
    cls,skills,goal=TASKS[task]
    layout=buttons(task,seed)
    facts=dict(**j,status='starting',requests=0,success=None,layout=layout)
    def save():(d/'attempt.json').write_text(json.dumps(facts,indent=2))
    save()
    lab=cls(ROOT/'.local/autobio/autobio',seed)
    facts.update(source=lab.source_hash,status='running',initial=lab.state()['native_success'])
    if not control:provider=load_provider('gemini' if model==GEMINI else 'dashscope')
    start=time.monotonic()
    history=[]
    try:
        for turn in range(LIMIT):
            image=screen(lab,layout,task)
            (d/f'{turn:02}.png').write_bytes(image)
            trace=dict(turn=turn,sha256=hashlib.sha256(image).hexdigest())
            if control:
                letter=next(l for l,(s,_) in layout.items() if s==skills[turn])
                x,y,r,b=layout[letter][1]
                raw=json.dumps(dict(button=letter,x=round((x+r)*500/1023),y=round((y+b)*500/639)))
            else:
                if model==GEMINI:
                    stamp=d.parent/'last-gemini'
                    if stamp.exists():time.sleep(max(0,float(stamp.read_text())+4.2-time.time()))
                    stamp.write_text(str(time.time()))
                remain=180-(time.monotonic()-start)
                if remain<.05:break
                text=prompt+'\nGoal: '+goal+f'\nTurn {turn+1} of {LIMIT}. Feedback: '+json.dumps(history)
                msg=[dict(type='image_url',image_url=dict(url='data:image/png;base64,'+base64.b64encode(image).decode())),dict(type='text',text=text)]
                facts['requests']+=1;save()
                t=time.monotonic()
                r=request_json(provider,'chat/completions',dict(model=model,messages=[dict(role='user',content=msg)],**params(model)),min(40,remain))
                raw=r['choices'][0]['message'].get('content') or ''
                trace.update(usage=r.get('usage') or {},model_returned=r.get('model'),latency=round(time.monotonic()-t,3))
            trace['text']=raw
            try:
                obj=json.loads(raw.strip().removeprefix('```json').removesuffix('```').strip())
                label,point=resolve(layout,obj)
                trace.update(label=label,point=point)
                key=label if method=='label' else point
                action=layout[key][0] if key else None
                trace['action']=action
                if time.monotonic()-start>=180:trace['feedback']='deadline'
                elif not action:trace['feedback']='missed all buttons'
                else:
                    try:
                        lab.action(action)
                        trace['feedback']=action
                    except (ValueError,AttributeError,TypeError) as error:
                        trace['controller_error']=type(error).__name__
                        trace['feedback']='rejected '+action
            except (ValueError,AttributeError,TypeError):
                trace['feedback']='invalid JSON or fields'
            history.append(trace['feedback'])
            trace['time']=round(time.monotonic()-start,3)
            with (d/'trace.jsonl').open('a') as log:print(json.dumps(trace),file=log)
            if lab.sealed or trace['time']>=180:break
        r=lab.export()
        r['metadata'].update(operator=model,trial_kind='development' if control else 'agent_trial',assistance='screen panel with shuffled expert-derived skills')
        (d/'record.json').write_text(json.dumps(r,indent=2))
        (d/'final.png').write_bytes(screen(lab,layout,task))
        facts.update(status='submitted' if lab.sealed else 'unsubmitted',success=bool(lab.sealed and r['native_success']),steps=len(history))
    except ProviderError as e:
        facts.update(status='infrastructure_error',error=e.kind,http=e.status)
    except Exception as e:
        facts.update(status='infrastructure_error',error=type(e).__name__)
        raise
    finally:
        facts.update(wall=round(time.monotonic()-start,3))
        save();lab.close()
def schedule():
    jobs=[]
    for k,seed in enumerate(SEEDS):
        for t,task in enumerate(TASKS):
            for i,model in enumerate(MODELS):
                for q in range(2):
                    jobs.append(dict(model=model,seed=seed,task=task,method=['point','label'][(i+k+t+q)%2]))
    return dict(jobs=jobs,request_limit=LIMIT,wall_s=180,timeout_s=40,prompt=prompt,settings={m:params(m) for m in MODELS},
        revision='v2 from cell 04. Controller exceptions reported as rejected skills. Cells 00-03 retained under v1. 00-01 affected by controller exceptions mislabeled as format feedback.',
        protocol='Paired randomized-layout screen panel. Same dual-field prompt in both conditions. Dispatch by label or geometric hit. Strict JSON, malformed actions consume requests. No native state or rewards sent to policy. Wall deadline limits dispatch, allows in-flight actions to finish. Unknowns excluded, no retries.',
        quota='No new start at 825k reported or estimated DashScope tokens cumulatively across the two studies, or 460 Gemini calls.',
        sha256={f:digest(ROOT/'scripts'/f) for f in ('robot_binding.py','screen_matrix.py','autobio_transfer.py','autobio_unscrew.py','autobio_bridge.py','eval_model_api.py')})
def used(root,model):
    tokens=calls=0
    for p in list((root.parent/'paired').glob('*/*/attempt.json'))+list(root.glob('*/attempt.json')):
        a=json.loads(p.read_text())
        if a.get('model',a.get('model_requested'))!=model:continue
        calls+=a['requests']
        f=p.with_name('trace.jsonl')
        rows=[json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []
        tokens+=sum(r['usage'].get('total_tokens') or 4000 for r in rows)+max(0,a['requests']-len(rows))*4000
    return tokens,calls
def queue(root,mode):
    root.mkdir(exist_ok=True)
    file=root/'plan.json'
    if not file.exists():file.write_text(json.dumps(schedule(),indent=2))
    assert json.loads(file.read_text())==schedule()
    for i,j in enumerate(schedule()['jobs']):
        if (root/'STOP').exists():break
        if mode=='test' and (i%12 or i>=48):continue
        m=j['model']
        if mode!='test':
            if (root/(m+'.stop')).exists() or (root.parent/'paired'/(m+'.stop')).exists():continue
            if m==GEMINI and len(list((root.parent/'paired').glob('2[0-3]/*/attempt.json')))<4:continue
            if len([p for p in (root.parent/'paired').glob('*/*/attempt.json') if json.loads(p.read_text())['model_requested']==m and (json.loads(p.read_text())['status'] in ('unsubmitted','submitted','infrastructure_error') or p.with_name('interruption.json').exists())])<8:continue
            tokens,calls=used(root,m)
            if (calls>=460 if m==GEMINI else tokens>=825000):continue
        d=root/f'{i:02}'
        if d.exists():continue
        d.mkdir()
        with (d/'log').open('w') as log:
            ret=subprocess.run([sys.executable,__file__,str(root),mode,str(i)],stdout=log,stderr=log)
        a=json.loads((d/'attempt.json').read_text())
        print(i,m,a['status'],a['success'],a['requests'],flush=True)
        if ret.returncode or a.get('http') in (400,401,403,404,429):(root/(m+'.stop')).write_text(str(i))
if __name__=='__main__':
    os.umask(0o077)
    root=Path(sys.argv[1]).resolve()
    mode=sys.argv[2]
    if len(sys.argv)==3:queue(root,mode)
    else:run(root/sys.argv[3].zfill(2),schedule()['jobs'][int(sys.argv[3])],mode=='test')