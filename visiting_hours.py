"""Edit two native-sound clips offline, or explicitly generate them using fal."""
from pathlib import Path
import argparse
import os
import re
import subprocess
from movie import ROOT, run, subtitles, fetch_video

SOURCE = ROOT/'Visiting Hours'
MODEL = 'https://queue.fal.run/fal-ai/kling-video/v3/standard/text-to-video'


def requests_for_shots():
    shots = re.findall(r'^\[(\d+)\] (.+)$', (SOURCE/'Higgsfield.txt').read_text(encoding='utf8'),re.M)
    if [d for d,_ in shots]!=['3','2','2','3','3'] or any(len(p)>512 for _,p in shots):
        raise ValueError('Check Kling shot lengths and 512-character per-shot limit.')
    base = dict(aspect_ratio='9:16', generate_audio=True)
    return dict(base, duration='10', shot_type='customize',
                multi_prompt=[dict(duration=d,prompt=p) for d,p in shots[:-1]]), dict(
                base,duration='3',prompt=shots[-1][1])


def edit(folder, out):
    folder, out = folder.resolve(),out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    clips=[folder/'cartoon.mp4',folder/'reality.mp4']
    for clip, length in zip(clips,[10,2]):
        if not clip.exists():
            raise SystemExit(f'Missing {clip.name}. See Visiting Hours/Higgsfield.txt.')
        seconds=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration',
                      '-of','csv=p=0',str(clip)]))
        if seconds < length-.1:
            raise SystemExit(f'{clip.name} is too short.')
    sub=out/'lines.ass'
    subtitles(sub,[])
    with sub.open('a',encoding='utf8') as f:
        for i,(a,b,words) in enumerate([(0,.74,'WAIT!'),(.74,2.85,'THE WHOLE BUCKET?'),
                (3.08,4.87,'EVERY SINGLE ONE.'),(5,5.84,'HOW MANY DATES'),
                (5.84,6.98,'HAVE YOU GOT?'),(7.12,7.83,'NONE.'),(7.98,8.52,"IT'S"),
                (8.52,9.82,'VISITING HOURS.')]):
            colour='65F7FF' if i in (0,2,5,7) else 'FFFFFF'
            style=r'{\pos(540,1120)\fs76\c&H'+colour+r'&\fscx90\fscy90\t(0,85,\fscx100\fscy100)}'
            f.write(f'Dialogue: 0,0:00:{a:05.2f},0:00:{b:05.2f},Pop,,0,0,0,,{style}{words}\n')
    filters=[]
    args=[]
    for i, duration in enumerate((10,2)):
        args+=['-i',str(clips[i])]
        filters+=[f'[{i}:v]fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,'
                  f'setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.15,trim=duration={duration},setpts=PTS-STARTPTS[v{i}]',
                  f'[{i}:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=duration={duration},asetpts=PTS-STARTPTS[a{i}]']
    filters+=['[v0][a0][v1][a1]concat=n=2:v=1:a=1[cut][sound]','[cut]ass=lines.ass[final]']
    music=folder/'music.wav'
    if music.exists():
        args+=['-i',str(music)]
        filters+=["[2:a]atrim=duration=12,volume='if(lt(t,0.65),0,if(lt(t,9.85),0.11,0.55))':eval=frame,afade=t=out:st=11.8:d=0.2[bed]",
                  '[sound][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:latency=1[mix]']
    run(args+['-filter_complex',';'.join(filters),'-map','[final]','-map','[mix]' if music.exists() else '[sound]',
              '-c:v','libx264','-preset','veryfast','-crf','17','-c:a','aac','-b:a','192k','-movflags','+faststart','reel.mp4'],out)
    (out/'caption.txt').write_text((SOURCE/'Higgsfield.txt').read_text(encoding='utf8').split('POST CAPTION\n\n')[-1],encoding='utf8')


def generate(folder):
    if not os.getenv('FAL_KEY'):
        raise SystemExit('Personal FAL_KEY required. No request sent.')
    folder.mkdir(exist_ok=True,parents=True)
    for name,payload in zip(('cartoon','reality'),requests_for_shots()):
        if (folder/f'{name}.mp4').exists():
            continue
        if (folder/f'{name}.id').exists():
            raise SystemExit('Check previous job in fal before submitting again.')
        fetch_video(folder,name,MODEL,payload)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--paid-fal',action='store_true',help='Submit up to 13 billable seconds with sound')
    opts=parser.parse_args()
    if opts.paid_fal:
        generate(SOURCE)
    edit(SOURCE,SOURCE)

