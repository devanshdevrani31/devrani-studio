"""Assemble a vertical edit with an original score and timed phrase captions."""
import base64
import os
from pathlib import Path
import re
import shutil
import subprocess
import textwrap
import time
from urllib.parse import urlsplit
import wave

ROOT = Path(__file__).resolve().parent
ART = ROOT / 'web/story.png'
DURATIONS = (2, 6, 2)
LENGTH = sum(DURATIONS)
MODEL = 'https://queue.fal.run/minimax/h3-max-turbo/'


def score(path, mood):
    import numpy as np
    rate = 44100
    mix = np.zeros(LENGTH * rate)
    rng = np.random.default_rng(42)

    def note(at, midi, level, length, kind='pluck'):
        offset = round(at * rate)
        target = mix[offset:offset + round(length * rate)]
        t = np.arange(len(target)) / rate
        phase = 2*np.pi*440*(2**((midi-69)/12))*t
        if kind == 'tap':
            signal = rng.normal(0, .35, len(t)) + np.sin(2*np.pi*(78*t + 1.8*(1-np.exp(-65*t))))
        else:
            signal = np.sin(phase) + .25*np.sin(phase*2.002) + .09*np.sin(phase*3.01)
        env = (1-np.exp(-t*(40 if kind == 'pad' else 500))) * np.exp(-5*t/length)
        target += level * signal * env

    if mood != 'silent':
        for beat in range(15):
            t = beat / 2
            note(t, [45, 50, 43, 43][beat//4], .27, .7)
            note(t+.24, [72, 76, 79, 81, 77, 74, 69, 72, 71, 74, 79, 77, 74, 76, 79][beat], .18, .55)
            if mood == 'bounce':
                note(t, 40, .28, .17, 'tap')
                note(t+.375, 64, .06, .075, 'tap')
        # A breath before the cut, then the melody resolves above a major chord.
        for chord_at, chord in [(8, [48,55,64,71])]:
            for i, key in enumerate(chord):
                note(chord_at + i*.04, key, .20, 3.9, 'pad')
        for t, key in [(8,84),(8.5,83),(8.75,79),(9.25,76)]:
            note(t, key, .23, 1.6)
            note(t+.18, key, .055, 1.6)
    mix[-22050:] *= np.linspace(1,0,22050)
    with wave.open(str(path), 'wb') as f:
        f.setparams((1,2,rate,0,'NONE','NONE'))
        f.writeframes((np.tanh(mix*1.6)*29000).astype('<i2').tobytes())


def subtitles(path, captions, pool=False):
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Pop,Arial Black,85,&H00FFFFFF,&H000000FF,&H00101010,&H70000000,-1,0,0,0,100,100,0,0,1,6,4,5,50,50,0,1
Style: Label,Arial,35,&H00FFFFFF,&H000000FF,&H70101010,&H80000000,-1,0,0,0,100,100,2,0,1,2,1,8,50,50,180,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def stamp(t):
        return f'0:00:{t:05.2f}'
    start = 0
    for i, (line, duration) in enumerate(zip(captions, DURATIONS)):
        clean = ' '.join(line.translate(str.maketrans('', '', '{}\\')).upper().split())
        phrases = re.split(r'(?<=[.!?])\s+', clean) if len(clean) > 15 else [clean]
        chunks = [chunk for phrase in phrases for chunk in textwrap.wrap(phrase, width=15)]
        first = start + (.18 if i == 2 else 0)
        step = (duration - (first-start) - .18) / max(len(chunks),1)
        for k, words in enumerate(chunks):
            a = first + k*step
            end = a+step
            if pool and i == 1 and chunks == ['JUST A TAP.', 'TOO HARD!']:
                a, end = [(2.06, 3.48), (4.15, 6.42)][k]
            y = (495 if i == 2 else 1420) if pool else 1310
            style = r'{\pos(540,' + str(y) + r')\fscx87\fscy87\t(0,95,\fscx100\fscy100)'
            style += (r'\c&H65F7FF&' if k == len(chunks)-1 else '') + '}'
            header += f'Dialogue: 0,{stamp(a)},{stamp(end)},Pop,,0,0,0,,{style}{words}\n'
        start += duration
    path.write_text(header, encoding='utf-8')


def ffmpeg():
    if binary := shutil.which('ffmpeg'):
        return binary
    from imageio_ffmpeg import get_ffmpeg_exe
    return get_ffmpeg_exe()


def run(args, cwd):
    return subprocess.run([ffmpeg(),'-nostdin','-v','error','-y', *args], cwd=cwd,
                          stdout=subprocess.PIPE, check=True, timeout=180).stdout


def panel(i):
    return f'crop=iw/3-8:ih:{i}*iw/3+4:0,crop=min(iw\\,ih*9/16):min(ih\\,iw*16/9)'


def animated_clip(folder, i, prompt, reference, art=ART):
    args = dict(prompt=prompt, duration=DURATIONS[i], resolution='768P')
    if reference:
        jpg = run(['-i', str(art), '-vf', panel(i), '-frames:v','1','-q:v','2',
                   '-f','image2pipe','-vcodec','mjpeg','pipe:1'],folder)
        args['image_url'] = 'data:image/jpeg;base64,' + base64.b64encode(jpg).decode()
    else:
        args['aspect_ratio'] = '9:16'
    endpoint = MODEL + ('image-to-video' if reference else 'text-to-video')
    fetch_video(folder,i,endpoint,args)


def fetch_video(folder, i, endpoint, args):
    import requests
    headers = {'Authorization': 'Key ' + os.environ['FAL_KEY']}
    job = requests.post(endpoint, json=args, headers=headers,timeout=60,allow_redirects=False)
    job.raise_for_status()
    info = job.json()
    (folder / f'{i}.id').write_text(info['request_id'])

    def fetch(url):
        if not url.startswith('https://queue.fal.run/'):
            raise ValueError('Unexpected queue host')
        res = requests.get(url, headers=headers, timeout=40, allow_redirects=False)
        res.raise_for_status()
        return res.json()

    for _ in range(300):
        time.sleep(3)
        state = fetch(info['status_url'])
        if state['status'] == 'COMPLETED':
            break
        if state['status'] not in ('IN_QUEUE', 'IN_PROGRESS'):
            raise RuntimeError('Provider job failed')
    else:
        raise TimeoutError('Check fal before retrying')
    url = fetch(info['response_url'])['video']['url']
    parts = urlsplit(url)
    if parts.scheme != 'https' or not (parts.hostname or '').endswith('.fal.media'):
        raise ValueError('Unexpected media host')
    with requests.get(url, stream=True, timeout=90, allow_redirects=False) as res:
        res.raise_for_status()
        if res.status_code != 200:
            raise ValueError('Unexpected response')
        with (folder / f'{i}.mp4').open('wb') as output:
            for data in res.iter_content(65536):
                if output.tell() > 100_000_000:
                    raise ValueError('Clip too large')
                output.write(data)


def motion_edit(folder, clip):
    """Conform a complete edit or two source clips to 240 frames before captioning."""
    parts = zip(clip, (sum(DURATIONS[:2]), DURATIONS[2])) if isinstance(clip, tuple) else [(clip, LENGTH)]
    inputs, filters, tracks = [], [], []
    for i, (path, seconds) in enumerate(parts):
        source = ['-protocol_whitelist', 'file,pipe', '-f', 'mov', '-i', str(path)]
        count = seconds * 24
        if path != ROOT/'web/table.mp4':
            frames = run(source + ['-vf', 'setpts=PTS-STARTPTS,fps=24,scale=2:2,format=gray',
                                   '-frames:v', str(count), '-f', 'rawvideo', 'pipe:1'], folder)
            if len(frames) < count * 4:
                raise ValueError(f'{path.name} must be at least {seconds} seconds long.')
        inputs.extend(source)
        filters.append(f'[{i}:v]setpts=PTS-STARTPTS,fps=24,trim=end_frame={count},'
                       'scale=1080:1920:force_original_aspect_ratio=increase,'
                       f'crop=1080:1920,setsar=1,format=yuv420p[v{i}]')
        tracks.append(f'[v{i}]')
    filters.append(''.join(tracks) + f'concat=n={len(tracks)}:v=1:a=0,ass=words.ass[final]')
    run(inputs + ['-i', 'score.wav', '-filter_complex', ';'.join(filters),
                  '-map', '[final]', '-map', f'{len(tracks)}:a', '-c:v', 'libx264', '-preset', 'veryfast',
                  '-crf', '17', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', 'reel.mp4'], folder)


def assemble(folder, captions, mood='bounce', motion=False, art=ART, clip=None, voice='off'):
    if mood == 'groove':
        from soundtrack import compose
        compose(folder/'score.wav', effects=clip == ROOT/'web/table.mp4')
    else:
        score(folder/'score.wav', mood)
    pool = clip == ROOT/'web/table.mp4'
    if voice == 'off':
        subtitles(folder/'words.ass', captions, pool=pool)
    else:
        import voiceover
        cues = voiceover.render(folder, captions, voice, pool)
        voiceover.mix(folder, cues)
        subtitles(folder/'words.ass', [])
        with (folder/'words.ass').open('a', encoding='utf-8') as stream:
            stream.writelines(voiceover.caption_events(cues, pool))
    if clip is not None:
        return motion_edit(folder, clip)
    args = []
    filters = []
    for i, duration in enumerate(DURATIONS):
        if motion:
            args += ['-protocol_whitelist','file,pipe','-i',f'{i}.mp4']
            source = 'fps=30,tpad=stop_mode=clone:stop_duration=5,'
        elif art is not None:
            args += ['-framerate','30','-i',str(art)]
            source = panel(i) + ','
        else:
            color = ('30344e', '205052', '66394e')[i]
            args += ['-f','lavfi','-i',f'color=c=0x{color}:s=1080x1920:r=30:d={duration}']
            source = ''
        hold = f'tpad=stop_mode=clone:stop_duration={duration},' if art is not None and not motion else ''
        filters.append(f'[{i}:v]{source}scale=1080:1920:force_original_aspect_ratio=increase,'
                       f'crop=1080:1920,setsar=1,format=yuv420p,{hold}trim=duration={duration},setpts=PTS-STARTPTS[v{i}]')
    filters.append('[v0][v1][v2]concat=n=3:v=1:a=0,ass=words.ass[final]')
    run(args+['-i','score.wav','-filter_complex',';'.join(filters),'-map','[final]','-map','3:a',
              '-c:v','libx264','-preset','veryfast','-crf','18','-c:a','aac','-b:a','160k',
              '-movflags','+faststart','reel.mp4'], folder)


if __name__ == '__main__':
    import json
    import tempfile
    story = json.loads((ROOT/'web/episodes.json').read_text(encoding='utf-8'))[0]
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        assemble(Path(temp),[scene[0] for scene in story[2:]])
        shutil.copyfile(Path(temp)/'reel.mp4',ROOT/'web/pilot.mp4')

