"""Side Pocket. Original five-bar stereo score and Foley for Just a tap."""
import wave

RATE = 44100


def compose(path, effects=False):
    import numpy as np

    rng = np.random.default_rng(16)
    tau = 2*np.pi
    mix = np.zeros((RATE*10, 2))

    def seconds(duration):
        return np.arange(round(duration*RATE)) / RATE

    def add(at, sound, pan=0, echo=False):
        for delay, gain, side in [(0, 1, pan), (.1875, .15, -.64), (.375, .09, .64)][:3 if echo else 1]:
            start = round((at+delay)*RATE)
            dest = mix[start:start+len(sound)]
            dest += gain * sound[:len(dest), None] * np.sqrt([1-side, 1+side])

    def tone(at, key, length, volume, instrument, pan=0):
        t = seconds(length)
        hz = 440 * 2**((key-69)/12)
        phase = tau*hz*t
        if instrument == 'bass':
            phase += .72*(1-np.exp(-84*t))
            y = np.tanh(1.43*np.sin(phase)+.47*np.sin(phase*2)+.18*np.sin(phase*3))
            env = (1-np.exp(-80*t))*np.exp(-1.6*t/length)
        elif instrument == 'keys':
            y = np.sin(phase+1.67*np.sin(phase*2)*np.exp(-12*t))+.37*np.sin(phase*1.005)
            env = (1-np.exp(-310*t))*np.exp(-3.2*t/length)
        else:
            vibrato = .182*np.sin(tau*5*t)
            y = np.sin(phase+vibrato)+.29*np.sin(phase*2+.8)+.22*np.sin(phase*.992)
            env = (1-np.exp(-80*t))*np.exp(-2.2*t/length)
        add(at, volume*y*env*np.clip((length-t)*62, 0, 1), pan, instrument != 'bass')

    def hit(at, kind, gain=1):
        t = seconds(.38)
        noise = rng.normal(size=len(t))
        if kind == 'kick':
            y = .76*np.sin(tau*(51*t+2.6*(1-np.exp(-53*t))))*np.exp(-13*t)
            y += noise*.12*np.exp(-300*t)
        elif kind == 'clap':
            y = .27*np.sin(tau*189*t)*np.exp(-34*t)
            for offset in [0,.009,.021]:
                y += .18*noise*(t>=offset)*np.exp(-42*(t-offset))
        else:
            y = .075*np.diff(noise, prepend=0)*np.exp(-t*(32 if kind=='open' else 95))
        add(at, gain*y, rng.uniform(-.45, .45) if kind in ('hat','open') else 0)

    # F#m9, Dmaj7, Bm9, C#7 and a brighter Amaj9 on the cut.
    for bar, (root, chord) in enumerate([(30,[57,61,64,68]),(26,[54,57,61,64]),
                                         (35,[57,62,66,73]),(25,[56,59,65,68]),(33,[56,61,64,71])]):
        start = bar*2
        for offset, step, length in [(0,0,.33),(.375,12,.10),(.75,7,.21),(1,0,.3),(1.375,12,.25),(1.75,7,.18)]:
            if bar == 3 and offset >= 1.3:
                continue
            tone(start+offset,root+step,length,.37,'bass')
        for k, key in enumerate(chord):
            pan = (k-1.5)/2.5
            tone(start+.013*k,key,.7 if bar!=4 else 1.9,.091,'keys',pan)
            if bar<4:
                tone(start+.755+.008*k,key,.39,.066,'keys',-pan)
        for offset in [0,.75,1,1.625]:
            if bar!=3 or offset<1.1:
                hit(start+offset,'kick')
        for offset in [.5,1.5]:
            if bar!=3 or offset<1:
                hit(start+offset,'clap')
        for step in range(8 if bar!=3 else 5):
            hit(start+step*.25+.012*(step%2),'open' if step in (3,7) else 'hat',.69+.22*(step%2))
        if bar in (1,2):
            for i in range(3):
                hit(start+1.625+i*.125,'hat',.46+i*.19)

    for beat, key in [(0,73),(.25,76),(.75,80),(1.25,76),(1.625,73),(1.75,71),
                      (2.25,69),(2.75,73),(3,76),(3.375,73),(4.25,78),(4.5,81),
                      (4.75,85),(5.375,81),(5.75,78),(6.25,77),(6.625,80),(7,83),
                      (8,85),(8.375,80),(8.75,76),(9,73),(9.25,76)]:
        tone(beat,key,.36 if beat<8 else .75,.115,'lead',.26*np.sin(beat*3))

    # A reverse cymbal resolves into the last chord.
    t = seconds(1.13)
    add(6.87, .095*np.diff(rng.normal(size=len(t)), prepend=0)*(t/1.13)**3)
    if effects:
        for start, gain, freq in [(3.5,.4,1420),(4,.62,1760),(4.49,.22,920),(4.98,.16,770),
                                  (9.31,.45,423),(9.44,.32,300),(9.57,.14,224)]:
            t = seconds(.17)
            click = sum(np.sin(tau*t*freq*m) for m in [1,1.73,2.38])*.52
            add(start,gain*(click+.45*rng.normal(size=len(t)))*np.exp(-68*t))
        t = seconds(1.23)
        rolling = np.convolve(rng.normal(size=len(t)),np.ones(42)/6.5,mode='same')
        add(8,.075*rolling*t)
    mix[-13230:] *= np.linspace(1,0,13230)[:, None]
    with wave.open(str(path),'wb') as out:
        out.setparams((2,2,RATE,0,'NONE','NONE'))
        out.writeframes((np.tanh(mix*1.27)*23100).astype('<i2').tobytes())
