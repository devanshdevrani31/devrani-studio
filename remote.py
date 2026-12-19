"""Manual render and reviewed publication commands for GitHub Actions."""
import hashlib
from datetime import datetime, timedelta, timezone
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
    if mode=='paid-kling-dialogue':
        if number != 1:
            raise ValueError('Select episode 1 for Visiting Hours.')
        from visiting_hours import generate, edit
        folder = ROOT/'renders/draft'
        generate(folder)
        edit(folder,folder)
        return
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


def schedule(ids, start):
    if not 1 <= len(ids) <= 7 or len(set(ids))!=len(ids) or not all(i.isdecimal() for i in ids):
        raise ValueError('Use one to seven different run IDs.')
    if not start:
        if len(ids)!=1:
            raise ValueError('Multiple drafts require a start time.')
        return [None]
    date = datetime.strptime(start,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    if date < now + timedelta(minutes=10) or date + timedelta(days=len(ids)-1) > now+timedelta(days=365):
        raise ValueError('Schedule at least ten minutes ahead and within a year.')
    return [(date+timedelta(days=i)).strftime('%Y-%m-%dT%H:%M:%SZ') for i in range(len(ids))]


def publish():
    token, profile = (os.environ.get(k,'').strip() for k in ['UPLOAD_POST_API_KEY','UPLOAD_POST_PROFILE'])
    if not token or not profile:
        sys.exit('Set both Upload-Post secrets first.')
    ids = os.environ['RUN'].split(',')
    dates = schedule(ids, os.environ.get('START_UTC','').strip())
    for run, date in zip(ids, dates):
        deliver(Path('reviewed')/run, date, profile, token)


def deliver(folder, date, profile, token):
    video = folder/'reel.mp4'
    caption = (folder/'caption.txt').read_text(encoding='utf-8')
    uid = hashlib.sha256(profile.encode()+video.read_bytes()).hexdigest()
    headers = {'Authorization':'Apikey '+token,'Idempotency-Key':uid}
    base = 'https://api.upload-post.com/api/'
    data = {'user':profile,'platform[]':'instagram','media_type':'REELS','title':caption,'request_id':uid}
    if date:
        data['scheduled_date'] = date
    else:
        data['async_upload'] = 'true'
    with video.open('rb') as f:
        response = requests.post(base+'upload',headers=headers,files={'video':('reel.mp4',f,'video/mp4')},
                                 data=data,
                                 timeout=120,allow_redirects=False)
    response.raise_for_status()
    if date:
        if response.status_code != 202 or not response.json().get('job_id'):
            sys.exit('Schedule unconfirmed. Verify the calendar before retrying.')
        print(f'Schedule accepted for {date}. Verify delivery in Upload-Post.')
        return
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
