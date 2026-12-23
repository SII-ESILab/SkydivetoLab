"""Extract a completed private trial's actual last decoded video frame.

This does not mark scientific review complete or authorize video publication.
No crops, interpolation, acceleration or generated pixels are used.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def extract(attempt_id,ffmpeg):
    if not re.fullmatch(r'[A-Za-z0-9_-]{8,120}',attempt_id):raise ValueError('Invalid attempt identifier')
    folder=ROOT/'evidence/private/api-batch'/attempt_id
    manifest=json.loads((folder/'attempt.json').read_text())
    if manifest['attempt_id']!=attempt_id or manifest['status'] not in ['submitted','unsubmitted','infrastructure_error']:
        raise ValueError('Only finalized attempts can be extracted')
    video=folder/'screen.mp4';candidate=folder/'final-candidate.png';audit=folder/'last-frame-extraction.json'
    video_sha=digest(video)
    if audit.exists():
        stored=json.loads(audit.read_text())
        if stored['original_video_sha256']!=video_sha or stored['frame_sha256']!=digest(candidate):
            raise ValueError('Existing extraction is stale; preserve and audit before changing it')
        return {'attempt_id':attempt_id,'reused':True,'candidate':str(candidate)}
    if candidate.exists():raise FileExistsError('Preserve existing candidate without extraction audit')
    result=subprocess.run([str(ffmpeg),'-v','error','-nostdin','-i',str(video),'-map','0:v:0','-an',
        '-progress','pipe:1','-nostats','-f','null','-'],capture_output=True,text=True,check=True,timeout=180)
    counts=re.findall(r'^frame=(\d+)\s*$',result.stdout,re.M)
    if not counts or int(counts[-1])<=0:raise ValueError('No decoded frames')
    count=int(counts[-1]);index=count-1
    subprocess.run([str(ffmpeg),'-v','error','-nostdin','-i',str(video),'-map','0:v:0','-an',
        '-vf',f'select=eq(n\\,{index})','-frames:v','1','-update','1',str(candidate)],check=True,capture_output=True,timeout=180)
    version=subprocess.check_output([str(ffmpeg),'-version'],text=True).splitlines()[0]
    data={'schema':'skydivetolab.actual-last-frame.v1','attempt_id':attempt_id,
          'original_video_sha256':video_sha,'decoded_frame_count':count,'selected_zero_based_index':index,
          'frame_file':candidate.name,'frame_sha256':digest(candidate),'ffmpeg':version,
          'method':'Full frame count, then select exact last decoded frame; no transformations',
          'scientific_visual_review_complete':False,'whole_video_publication_privacy_review_complete':False}
    audit.write_text(json.dumps(data,indent=2)+'\n')
    return {'attempt_id':attempt_id,'reused':False,'frames':count,'candidate':str(candidate)}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('attempt_id');p.add_argument('--ffmpeg',required=True,type=Path)
    a=p.parse_args();print(json.dumps(extract(a.attempt_id,a.ffmpeg)))
