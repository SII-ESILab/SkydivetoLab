"""Paired screen-only evaluation using the same frozen notes for every provider."""
import argparse, hashlib, json, os, subprocess, sys, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import imageio_ffmpeg
import run_api_trial as trial
from eval_model_api import request_json, ProviderError

ROOT=trial.ROOT
MODELS=['qwen3-vl-plus','deepseek-v4.1-flash-1214','gemini-3.1-flash-lite',
        'qwen4-max','glm-5.4','kimi-k3.1-pro']
TASKS=['eds-point','eds-area-maps','sem-scan','xrd-scan']
COHORT='screen-notes-20261219-a'
GEMINI=MODELS[2]
def parameters(model):
    if model==GEMINI:
        fields=dict(action='string',x='integer',y='integer',to_x='integer',to_y='integer',
                    direction='string',steps='integer',key='string',text='string',seconds='number')
        schema=dict(type='object',properties={k:dict(type=v) for k,v in fields.items()},
                    required=['action'],additionalProperties=False)
        return dict(reasoning_effort='minimal',max_tokens=192,
            response_format=dict(type='json_schema',json_schema=dict(name='screen_action',strict=True,schema=schema)))
    if model=='glm-5.4':return dict(reasoning_effort='low',max_tokens=768)
    return dict(enable_thinking=False,max_tokens=192)

def pixels(action):
    a=action.copy()
    for key in ('x','y','to_x','to_y'):
        if key not in a:continue
        if type(a[key]) not in (int,float) or not 0<=a[key]<=1000:raise ValueError('Coordinate outside 0..1000')
        a[key]=round(a[key]*(1279 if key.endswith('x') else 899)/1000)
    return a

def run_policy(out,model):
    execute=trial.execute
    trial.execute=lambda action,tool,env:execute(pixels(action),tool,env)
    trial.INSTRUCTIONS=trial.INSTRUCTIONS.replace('Coordinates are absolute pixels on a 1280x900 screen: 0 <= x,to_x < 1280 and\n0 <= y,to_y < 900.',
        'Use normalized coordinates from 0 to 1000 on each axis. Top left is (0,0) and bottom right is (1000,1000).')
    def infer(provider,model,instructions,prompt,image,limit,timeout):
        start=time.monotonic()
        if model==GEMINI:
            stamp=out/'gemini-last'
            if stamp.exists():time.sleep(max(0,float(stamp.read_text())+4.2-time.time()))
            stamp.write_text(str(time.time()))
        msg=[dict(type='image_url',image_url=dict(url=image)),dict(type='text',text=instructions+'\n'+prompt)]
        payload=dict(model=model,messages=[dict(role='user',content=msg)],**parameters(model))
        seconds=timeout-(time.monotonic()-start)
        if seconds<=0:raise ProviderError('request_timeout')
        r=request_json(provider,'chat/completions',payload,seconds)
        choice=r['choices'][0]
        return dict(text=choice['message'].get('content') or '',usage=r.get('usage') or {},
            model_returned=r.get('model'),response_id=r.get('id'),status=choice.get('finish_reason'))
    trial.infer=infer
    trial.main()

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def plan():
    files=['scripts/screen_matrix.py','scripts/run_api_trial.py','scripts/eval_model_api.py','dist/instruments.json']
    files+=['research/guidance/'+s+'.txt' for s in ('eds','sem','xrd')]
    runs=[]
    for i,m in enumerate(MODELS):
        for j in range(4):
            t=TASKS[(i+j)%4]
            for k in range(2):
                runs.append(dict(model=m,task=t,notes=bool((i+j+k)%2)))
    return dict(cohort=COHORT,runs=runs,settings={m:parameters(m) for m in MODELS},
        sha256={f:digest(ROOT/f) for f in files},budget_s=180,max_requests=40,repeat=1,
        outcomes='Submitted checker result or unsubmitted failure. Infrastructure faults unknown. No replacements.',
        protocol='One 1280x900 observation per call, normalized [0,1000] per axis, last 16 actions, visible hints. Frozen notes treatment. No retries.',
        quota='Skip next run after 700k reported tokens per DashScope model. Gemini single lane 4.2s spacing. Stop model on quota/auth error.')
def lane(index,root,port):
    runtime=ROOT/'.local/agent-display/runtime/usr'
    for i,job in enumerate(plan()['runs']):
        model=job['model']
        if MODELS.index(model)%3!=index:continue
        path=root/f'{i:02}'
        if path.exists():continue
        if (root/(model+'.stop')).exists() or (root/'STOP').exists():continue
        path.mkdir()
        (path/'job.json').write_text(json.dumps(job))
        cmd=[sys.executable,__file__,'policy',str(root),'--output-root',str(path),'--provider',
            'gemini' if model==GEMINI else 'dashscope','--model',model,'--task',job['task'],
            '--cohort',COHORT,'--max-output-tokens',str(parameters(model)['max_tokens']),
            '--display',str(94+index),'--port',str(port),'--xvfb',str(runtime/'bin/Xvfb'),
            '--xdotool',str(runtime/'bin/xdotool'),'--runtime-lib',str(runtime/'lib/x86_64-linux-gnu'),
            '--ffmpeg',imageio_ffmpeg.get_ffmpeg_exe()]
        if job['notes']:cmd+=['--guidance',str(ROOT/'research/guidance'/(job['task'][:3]+'.txt'))]
        with (path/'log').open('w') as log:
            result=subprocess.run(cmd,stdout=log,stderr=log)
        attempts=list(path.glob('*/attempt.json'))
        a=json.loads(attempts[0].read_text()) if attempts else {}
        total=0
        for f in root.glob('*/job.json'):
            if json.loads(f.read_text())['model']!=model:continue
            for trace in f.parent.glob('*/trace.jsonl'):
                for line in trace.read_text().splitlines():
                    usage=json.loads(line)['usage']
                    total+=usage.get('total_tokens') or 4000
        print(i,model,a.get('status'),a.get('outcome'),a.get('requests'),total,flush=True)
        if result.returncode or total>=700000 or a.get('http_status') in (400,401,403,404,429) or a.get('error_kind')=='instrument_service_unavailable':
            (root/(model+'.stop')).write_text(str(i))
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1]=='policy':
        root=Path(sys.argv[2])
        del sys.argv[1:3]
        run_policy(root,sys.argv[sys.argv.index('--model')+1])
    else:
        root=Path(sys.argv[1]).resolve()
        root.mkdir(exist_ok=True)
        frozen=root/'matrix.json'
        if not frozen.exists():frozen.write_text(json.dumps(plan(),indent=2))
        assert json.loads(frozen.read_text())==plan()
        (root/'pid').write_text(str(os.getpid()))
        with ThreadPoolExecutor(3) as pool:list(pool.map(lambda i:lane(i,root,int(sys.argv[2])),range(3)))
