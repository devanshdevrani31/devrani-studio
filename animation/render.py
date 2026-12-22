"""Build the motion demo locally after compiling animation/table.cpp."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from movie import ROOT, assemble, ffmpeg, run
from reels import WEB, read_draft, prompt_pack

OUT = ROOT / 'renders/just-a-tap'
FPS = 24


def trace(binary, width, samples, workers):
    height = width * 16 // 9
    start = time.monotonic()

    def frame(index):
        count = samples * (2 if index >= 8*FPS else 1)
        return subprocess.check_output([str(binary), str(index/FPS), str(width),
                                        str(height), str(count)])

    cmd = [ffmpeg(), '-nostdin', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-video_size', f'{width}x{height}', '-r', str(FPS), '-i', 'pipe:0', '-c:v', 'libx264',
           '-vf','hqdn3d=2.6:2.2:1.6:1.4','-threads', '4', '-crf', '15', '-preset', 'fast', '-pix_fmt', 'yuv420p',
           '-movflags', '+faststart', str(OUT/'table.mp4')]
    with ThreadPoolExecutor(workers) as pool, subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        # Keep only a small window of complete frames in RAM.
        for base in range(0, FPS*10, workers*2):
            for pixels in pool.map(frame, range(base, min(FPS*10, base+workers*2))):
                if len(pixels) != width*height*3:
                    raise RuntimeError('Incomplete frame')
                encoder.stdin.write(pixels)
            print(f'Frame {min(base+workers*2,FPS*10)} of {FPS*10} · {time.monotonic()-start:.1f}s', flush=True)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('Failed to encode the animation')
    shutil.copyfile(OUT/'table.mp4', WEB/'table.mp4')


def finish():
    clip = WEB/'table.mp4'
    demo = WEB/'examples/just-a-tap.json'
    story = read_draft(demo)
    run(['-ss', '0.68', '-i', str(clip), '-frames:v', '1', '-q:v', '2', str(WEB/'cover.jpg')], OUT)
    run(['-i',str(clip),'-vf',r'select=eq(n\,16)+eq(n\,58)+eq(n\,210),scale=405:720,tile=3x1',
         '-frames:v','1',str(demo.with_suffix('.png'))], OUT)
    assemble(OUT, [s[0] for s in story['shots']], story['mood'], clip=clip)
    (OUT/'caption.txt').write_text(story['post'],encoding='utf-8')
    (OUT/'prompts.txt').write_text(prompt_pack(story),encoding='utf-8')
    shutil.copyfile(OUT/'reel.mp4', WEB/'just-a-tap.mp4')
    print(OUT/'reel.mp4')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',type=Path,help='Path to the compiled renderer. Omit to remix existing footage.')
    parser.add_argument('--width',type=int,choices=(360,540,720,1080),default=720)
    parser.add_argument('--samples',type=int,default=5)
    parser.add_argument('--workers',type=int,default=6)
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True,parents=True)
    if args.binary:
        trace(args.binary.resolve(), args.width, args.samples, args.workers)
    finish()
