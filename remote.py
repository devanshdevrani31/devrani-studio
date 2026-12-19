"""Manual render and reviewed publication commands for GitHub Actions."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

import requests


def render():
    from movie import ROOT, animated_clip, assemble
    number = int(os.environ['EPISODE'])
    mode = os.environ['MODE']
    if not 1 <= number <= 7 or mode not in ('pilot','paid-motion'):
        raise ValueError('Invalid draft selection')
    if mode=='pilot' and number!=1:
        raise ValueError('Only episode one has pilot artwork.')
    title, place, *shots = json.loads((ROOT/'web/episodes.json').read_text(encoding='utf-8'))[number-1]
    folder = ROOT/'renders/draft'
    folder.mkdir(parents=True,exist_ok=True)
    if mode=='paid-motion':
        if not os.getenv('FAL_KEY'):
            sys.exit('Set your personal FAL_KEY in GitHub Actions secrets.')
        for i, (_,action) in enumerate(shots):
            look = ('Photorealistic phone footage. Avoid identifiable faces.' if i==2 else
                    'Cinematic stylized 3D cartoon. Rio is a fictional 26-year-old man with warm brown skin, wavy black hair, black tee and thin silver chain.')
            prompt = f'{look} Setting: {place}. {action} Single vertical shot, no lettering.'
            animated_clip(folder,i,prompt,number==1)
    assemble(folder,[s[0] for s in shots],motion=mode=='paid-motion')
    caption = f'{shots[0][0]}\n\n{title} • Episode {number}\nOriginal AI story. The realistic ending is AI-generated too.'
    (folder/'caption.txt').write_text(caption,encoding='utf-8')


def publish():
    token, profile = (os.environ.get(k,'').strip() for k in ['UPLOAD_POST_API_KEY','UPLOAD_POST_PROFILE'])
    if not token or not profile:
        sys.exit('Set both Upload-Post secrets first.')
    folder = Path('reviewed')
    video = folder/'reel.mp4'
    caption = (folder/'caption.txt').read_text(encoding='utf-8')
    uid = hashlib.sha256(profile.encode()+video.read_bytes()).hexdigest()
    headers = {'Authorization':'Apikey '+token,'Idempotency-Key':uid}
    base = 'https://api.upload-post.com/api/'
    with video.open('rb') as f:
        response = requests.post(base+'upload',headers=headers,files={'video':('reel.mp4',f,'video/mp4')},
                                 data={'user':profile,'platform[]':'instagram','media_type':'REELS',
                                       'title':caption,'async_upload':'true','request_id':uid},
                                 timeout=120,allow_redirects=False)
    response.raise_for_status()
    request_id = response.json().get('request_id',uid)
    for _ in range(50):
        time.sleep(6)
        result = requests.get(base+'uploadposts/status',headers={'Authorization':headers['Authorization']},
                              params={'request_id':request_id},timeout=15,allow_redirects=False)
        result.raise_for_status()
        state = result.json()
        if state.get('status') in ('completed','failed','partial','error'):
            results = state.get('results',[])
            if any(row.get('platform')=='instagram' and row.get('success') is True for row in results):
                print('Instagram publication confirmed.')
                return
            break
    sys.exit('Publication unconfirmed. Check Upload-Post and Instagram before retrying.')


if __name__=='__main__':
    {'render':render,'publish':publish}[sys.argv[1]]()
