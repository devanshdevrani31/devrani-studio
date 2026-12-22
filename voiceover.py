"""Optional local speech synthesis for short Studio captions. No network calls."""
import functools
import importlib.util
import re
import textwrap
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = HERE / '.venv' / 'voice'
MODEL = MODELS / 'kokoro-v1.0.fp16.onnx'
VOICES = MODELS / 'voices-v1.0.bin'
MODES = ('off', 'duet', 'heart', 'michael')
RATE = 44100


def available():
    return MODEL.is_file() and VOICES.is_file() and importlib.util.find_spec('kokoro_onnx') is not None


@functools.lru_cache(maxsize=1)
def engine():
    if not available():
        raise ValueError('Install the local voice files first. See README.md.')
    import onnxruntime as rt
    from kokoro_onnx import Kokoro
    options = rt.SessionOptions()
    options.intra_op_num_threads = 3
    options.inter_op_num_threads = 1
    session = rt.InferenceSession(str(MODEL), options, providers=['CPUExecutionProvider'])
    return Kokoro.from_session(session, str(VOICES))


def schedule(captions, mode, pool):
    """Split the middle exchange on its first sentence boundary."""
    if mode not in MODES[1:]:
        raise ValueError('Choose a voiceover style.')
    first, middle, last = captions
    parts = re.split(r'(?<=[.!?])\s+', middle.strip(), maxsplit=1)
    a, b = 'af_heart', 'am_michael'
    if mode == 'heart':
        b = a
    elif mode == 'michael':
        a = b
    lines = [(0.12, 1.94, a, first)]
    if len(parts) == 1:
        lines.append((2.55, 7.72, b, middle))
    elif pool:
        lines.extend([(2.09, 3.47, b, parts[0]), (4.39, 6.48, a, parts[1])])
    else:
        lines.extend([(2.28, 4.82, b, parts[0]), (5.00, 7.76, a, parts[1])])
    lines.append((8.20, 9.91, b, last))
    return lines


def speak(text, voice, seconds, folder):
    import numpy as np
    from movie import run
    audio, rate = engine().create(text, voice=voice, lang='en-us', speed=1.0)
    active = np.flatnonzero(abs(audio) > .007)
    if not len(active):
        raise ValueError('Voiceover produced no speech. Check the caption text.')
    audio = audio[max(0, active[0]-int(.026*rate)):active[-1]+int(.06*rate)]
    tempo = max(1, len(audio)/rate/(seconds-.055))
    if tempo > 1.42:
        raise ValueError(f'Shorten the spoken line “{text}” to fit the shot.')
    with wave.open(str(folder/'speech.wav'), 'wb') as out:
        out.setparams((1,2,rate,0,'NONE','NONE'))
        out.writeframes((np.clip(audio,-1,1)*32760).astype('<i2').tobytes())
    data = run(['-i','speech.wav','-af',f'highpass=f=72,atempo={tempo:.5f}',
                '-ar',str(RATE),'-ac','1','-f','f32le','pipe:1'],folder)
    samples = np.frombuffer(data, dtype='<f4')
    if not len(samples) or not np.isfinite(samples).all():
        raise ValueError('Voice synthesis failed.')
    samples = samples[:round(seconds*RATE)]
    level = np.sqrt(np.mean(samples**2))
    if level < 1e-5:
        raise ValueError('The spoken line is silent.')
    samples = .84*np.tanh(samples*(.23/level))
    n = min(len(samples)//2,round(RATE*.009))
    if n:
        samples[:n] *= np.linspace(0,1,n)
        samples[-n:] *= np.linspace(1,0,n)
    return samples


def write_wav(path, samples):
    import numpy as np
    with wave.open(str(path),'wb') as out:
        out.setparams((samples.shape[1],2,RATE,0,'NONE','NONE'))
        out.writeframes((np.clip(samples,-1,1)*32760).astype('<i2').tobytes())


def render(folder, captions, mode, pool=False):
    """Return timed captions and a dry narration stem. Fit every line before rendering video."""
    import numpy as np
    narration = np.zeros(RATE*10)
    cues = []
    for start, stop, speaker, text in schedule(captions,mode,pool):
        speech = speak(text,speaker,stop-start,folder)
        i = round(start*RATE)
        narration[i:i+len(speech)] = speech
        end = start+len(speech)/RATE
        cues.append((start,end,stop,text))
    write_wav(folder/'narration.wav',narration[:,None])
    return cues


def mix(folder, cues):
    """Reduce the music just before each line and recover smoothly after it."""
    import numpy as np
    def read(name):
        with wave.open(str(folder/name),'rb') as src:
            if src.getframerate()!=RATE or src.getsampwidth()!=2:
                raise ValueError('Invalid audio format.')
            return np.frombuffer(src.readframes(src.getnframes()),dtype='<i2').reshape(-1,src.getnchannels())/32768
    bed = read('score.wav')
    voice = read('narration.wav')
    t = np.arange(len(voice))/RATE
    gain = np.full(len(voice),.78)
    for start,end,_,_ in cues:
        gain = np.minimum(gain, np.interp(t,[start-.12,start,end+.045,end+.32],[.78,.205,.205,.78]))
    music = np.broadcast_to(bed,(len(voice),2))*gain[:,None]
    write_wav(folder/'score.wav', .94*np.tanh((voice+music)*1.12))


def caption_events(cues, pool):
    """Time one or two lines of captions to each spoken phrase."""
    for start,end,stop,text in cues:
        clean = ' '.join(text.translate(str.maketrans('', '', '{}\\')).upper().split())
        rows = textwrap.wrap(clean, width=15)
        groups = [r'\N'.join(rows[i:i+2]) for i in range(0,len(rows),2)]
        for i, words in enumerate(groups):
            a = start + i*(end-start)/len(groups)
            b = start + (i+1)*(end-start)/len(groups)
            if i==len(groups)-1:
                b = min(stop, max(end+.34,start+1.18))
            y = (485 if start>=8 else 1420) if pool else 1310
            color = r'\c&H65F7FF&' if i==len(groups)-1 else ''
            style = rf'{{\pos(540,{y})\fscx90\fscy90\t(0,85,\fscx100\fscy100){color}}}'
            yield f'Dialogue: 0,0:00:{a:05.2f},0:00:{b:05.2f},Pop,,0,0,0,,{style}{words}\n'
