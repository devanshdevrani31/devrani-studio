"""On-device cuts from a single user-selected MP4 or MOV."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import movie
import soundtrack
import voiceover


# The checkout can live in OneDrive. Keep private media outside the checkout.
HOME = Path(os.environ.get('LOCALAPPDATA') or Path.home() / '.local' / 'share') / 'Devrani Studio'
MAX_BYTES = 512 * 1024**2
MAX_SECONDS = 300
HZ = 10  # Edit points and analysis samples use tenths of a second.
SIDE = 72
SOURCE = ['-protocol_whitelist', 'file', '-f', 'mov', '-enable_drefs', '0', '-threads', '4']


def receive(stream, length, key):
    if not 0 < length <= MAX_BYTES:
        raise ValueError('Choose an MP4 or MOV up to 512 MB.')
    folder = HOME / 'drafts' / key
    folder.mkdir(parents=True)
    try:
        with (folder / 'source.mp4').open('xb') as dest:
            while length:
                block = stream.read(min(length, 256 * 1024))
                if not block:
                    raise ValueError('Import interrupted. Choose the file again.')
                dest.write(block)
                length -= len(block)
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    return folder


def suggest(motion, level):
    """Find a continuous highlight. Prefer quiet edit points around active sound."""
    import numpy as np
    n = len(motion)
    sound = np.clip((20 * np.log10(np.maximum(level, 1e-6)) + 48) / 30, 0, 1)
    activity = np.clip((motion - 1) / 12, 0, 1) + 1.4 * sound
    active = np.flatnonzero(activity > .1)
    first, last = 0, n
    if len(active):
        padding = HZ // 2
        first = max(0, int(active[0]) - padding)
        last = min(n, int(active[-1]) + 1 + padding)
        if last - first < 3 * HZ:
            first, last = 0, n
    width = min(last - first, 10 * HZ)
    scores = np.convolve(activity[first:last], np.ones(width), 'valid')
    # Avoid cutting through sustained sound when a nearby pause works.
    edges = np.minimum(np.r_[0, sound], np.r_[sound, 0])
    scores -= 3 * (edges[first:last-width+1] + edges[first+width:last+1])
    start = first + int(scores.argmax())
    return start, start + width


def analyze(folder):
    import numpy as np
    args = [movie.ffmpeg(), '-nostdin', '-v', 'error', *SOURCE, '-i', 'source.mp4',
            '-t', str(MAX_SECONDS + 1)]
    vf = (f'fps={HZ}:round=down,scale={SIDE}:{SIDE}:force_original_aspect_ratio=increase,'
          f'crop={SIDE}:{SIDE},format=rgb24')
    video = subprocess.run(args + ['-map', '0:V:0', '-vf', vf, '-f', 'rawvideo', 'pipe:1'],
                           cwd=folder, capture_output=True, timeout=180)
    if video.returncode or not video.stdout:
        raise ValueError('Cannot decode this video. Try a playable MP4 or MOV.')
    frames = np.frombuffer(video.stdout, np.uint8).reshape(-1, SIDE, SIDE, 3)
    n = len(frames)
    if not HZ <= n <= HZ * MAX_SECONDS:
        raise ValueError('Choose between 1 second and 5 minutes of footage.')
    # Subsample before widening to float to bound memory even for five minutes.
    pixels = frames[:, ::3, ::3].mean(axis=3, dtype=np.float32)
    motion = np.r_[0, np.abs(np.diff(pixels, axis=0)).mean(axis=(1, 2))]
    audio = subprocess.run(args + ['-map', '0:a:0', '-ac', '1', '-ar', '8000', '-f', 's16le', 'pipe:1'],
                           cwd=folder, capture_output=True, timeout=60)
    if (audio.returncode or not audio.stdout) and b'matches no streams' not in audio.stderr:
        raise ValueError('Cannot read the audio track. Try an MP4 with AAC audio.')
    level = np.zeros(n)
    if audio.stdout:
        pcm = np.frombuffer(audio.stdout, '<i2').astype(np.float32) / 32768
        samples = 8000 // HZ
        count = min(n, len(pcm) // samples)
        level[:count] = np.sqrt((pcm[:count*samples].reshape(count, samples)**2).mean(axis=1))
    start, end = suggest(motion, level)
    thumbs = frames[((np.arange(12) + .5) * n / 12).astype(int)]
    subprocess.run([movie.ffmpeg(), '-nostdin', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                    '-s', f'{SIDE}x{SIDE}', '-i', 'pipe:0', '-vf', 'tile=12x1', '-frames:v', '1',
                    '-q:v', '3', 'strip.jpg'], cwd=folder, input=thumbs.tobytes(), check=True, timeout=20)
    info = dict(duration=n, start=start, end=end, audio=bool(audio.stdout))
    (folder / 'analysis.json').write_text(json.dumps(info), encoding='utf-8')
    return info


def draft(key):
    if not isinstance(key, str) or not re.fullmatch('[a-f0-9]{32}', key):
        raise ValueError('Choose a local video first.')
    folder = HOME / 'drafts' / key
    if not (folder / 'analysis.json').is_file() or not (folder / 'source.mp4').is_file():
        raise ValueError('Local video unavailable. Choose the file again.')
    return folder, json.loads((folder / 'analysis.json').read_text(encoding='utf-8'))


def validate(edit):
    if not isinstance(edit, dict):
        raise ValueError('Expected a local edit.')
    folder, info = draft(edit.get('source'))
    start, end = edit.get('start'), edit.get('end')
    if (type(start) is not int or type(end) is not int or not 0 <= start < end <= info['duration']
            or not HZ <= end - start <= 30 * HZ):
        raise ValueError('Choose 1–30 seconds within this video.')
    audio, music = edit.get('audio'), edit.get('music')
    if audio not in ('original', 'mute', *voiceover.MODES[1:]):
        raise ValueError('Choose an audio track.')
    if audio == 'original' and not info['audio']:
        raise ValueError('This video has no original audio.')
    if music not in ('silent', 'soft', 'bounce', 'groove') or edit.get('frame') not in ('fill', 'fit'):
        raise ValueError('Choose a soundtrack and framing.')
    lines = edit.get('lines')
    if (not isinstance(lines, list) or len(lines) != 3
            or any(not isinstance(s, str) or len(s) > 60 or not s.isprintable() for s in lines)):
        raise ValueError('Use up to 60 characters per on-screen line.')
    if audio in voiceover.MODES[1:]:
        if not voiceover.available():
            raise ValueError('Install the local voice files first. See README.md.')
        if end - start != 10 * HZ or not all(s.strip() for s in lines):
            raise ValueError('Voiceover needs a 10-second cut and three caption lines.')
    return folder / 'source.mp4'


def make_sound(folder, edit):
    music, audio = edit['music'], edit['audio']
    if music == 'groove':
        soundtrack.compose(folder / 'score.wav')
    elif music != 'silent' or audio in voiceover.MODES[1:]:
        movie.score(folder / 'score.wav', music)
    if audio in voiceover.MODES[1:]:
        cues = voiceover.render(folder, edit['lines'], audio)
        voiceover.mix(folder, cues)
    else:
        length = (edit['end'] - edit['start']) / HZ
        cues = [(a * length, b * length, b * length, text)
                for a, b, text in zip((0, .2, .8), (.2, .8, 1), edit['lines'])]
    movie.subtitles(folder / 'words.ass', [])
    with (folder / 'words.ass').open('a', encoding='utf-8') as stream:
        stream.writelines(voiceover.caption_events(cues, False))


def render(key, source, edit):
    output = HOME / 'renders' / key
    output.mkdir(parents=True)
    seconds = (edit['end'] - edit['start']) / HZ
    with tempfile.TemporaryDirectory(dir=output) as temp:
        folder = Path(temp)
        make_sound(folder, edit)
        args = [*SOURCE, '-ss', str(edit['start'] / HZ), '-i', str(source)]
        original = edit['audio'] == 'original'
        bed = (folder / 'score.wav').exists()
        if bed:
            args += ['-stream_loop', '-1', '-i', 'score.wav']
        size = '1080:1920'
        framing = ('increase,crop=' + size if edit['frame'] == 'fill' else
                   'decrease,pad=' + size + ':(ow-iw)/2:(oh-ih)/2:color=0x101113')
        vf = f'fps=30,scale={size}:force_original_aspect_ratio={framing},setsar=1,format=yuv420p'
        if any(edit['lines']):
            vf += ',ass=words.ass'
        args += ['-map', '0:V:0', '-vf', vf]
        filters = []
        if original:
            filters.append(f'[0:a:0]aresample=async=1:first_pts=0,apad,atrim=duration={seconds}[speech]')
        if bed:
            gain = .16 if original else 1
            filters.append(f'[1:a]volume={gain},atrim=duration={seconds},'
                           f'afade=t=out:st={seconds-.15}:d=0.15[bed]')
        if original and bed:
            filters.append('[speech][bed]amix=inputs=2:duration=first:normalize=0[mix]')
        if filters:
            track = '[mix]' if original and bed else '[speech]' if original else '[bed]'
            args += ['-filter_complex', ';'.join(filters), '-map', track, '-c:a', 'aac', '-b:a', '192k']
        movie.run(args + ['-t', str(seconds), '-map_metadata', '-1', '-map_chapters', '-1',
                          '-c:v', 'libx264', '-threads', '4',
                          '-preset', 'veryfast', '-crf', '19', '-movflags', '+faststart', 'reel.mp4'], folder)
        (folder / 'reel.mp4').replace(output / 'reel.mp4')
