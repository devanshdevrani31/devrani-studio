"""Local-only Devrani Studio. Start with python studio.py."""
import json
import os
import re
import shutil
import threading
import uuid
import local_cut
import voiceover
from review import CUTS, DEST
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from movie import ROOT, animated_clip, assemble, ffmpeg
from reels import WEB, library, has_art, footage, prompts, prompt_pack, validate_story

PORT = 8788
HOST = f'127.0.0.1:{PORT}'
OUT = ROOT / 'renders'
ASSETS = {'/': 'index.html', '/studio.js': 'studio.js', '/studio.css': 'studio.css',
          '/cut': 'cut.html', '/cut.js': 'cut.js', '/cut.css': 'cut.css',
          '/story.png': 'story.png', '/pilot.mp4': 'pilot.mp4', '/episodes.json': 'episodes.json',
          '/avatar.png': 'avatar.png', '/cover.jpg': 'cover.jpg', '/icons.svg': 'icons.svg', '/table.mp4': 'table.mp4',
          '/just-a-tap.mp4': 'just-a-tap.mp4'}
jobs = {}
lock = threading.Lock()


def validate(d):
    if not isinstance(d, dict) or d.get('mode') not in ('motion', 'preview'):
        raise ValueError('Choose an export mode.')
    story = validate_story(d.get('story'))
    if story.get('voice','off') != 'off' and not voiceover.available():
        raise ValueError('Install the local voice files first. See README.md.')
    if type(d.get('reference')) is not bool or not isinstance(d.get('source'), str):
        raise ValueError('Invalid source settings.')
    art = library()[0].get(d['source'], (None, None))[1]
    if d['reference'] and not has_art(art):
        raise ValueError('This story has no reference frames.')
    if d['mode'] == 'motion':
        if not os.getenv('FAL_KEY'):
            raise ValueError('Set FAL_KEY on the server and restart Studio.')
        if d.get('approve') is not True:
            raise ValueError('Confirm the billed render first.')
    try:
        import numpy
        ffmpeg()
        if d['mode'] == 'motion':
            import requests
    except (ImportError, RuntimeError) as error:
        raise ValueError('Install requirements.txt before rendering.') from error
    return story, art if has_art(art) else None


def build(key, d, story, art):
    folder = OUT / key
    motion = d['mode'] == 'motion'
    try:
        folder.mkdir(parents=True)
        voice = story.get('voice','off')
        if motion:
            for i, prompt in enumerate(prompts(story)):
                jobs[key] = dict(status=f'Generating shot {i+1} of 3')
                animated_clip(folder, i, prompt, d['reference'], art)
        jobs[key] = dict(status='Making voiceover and mixing sound' if voice!='off' else 'Mixing music and captions')
        clip = footage(d['source']) if not motion else None
        assemble(folder, [s[0] for s in story['shots']], story['mood'], motion, art, clip, voice)
        (folder/'caption.txt').write_text(story['post'], encoding='utf-8')
        (folder/'prompts.txt').write_text(prompt_pack(story), encoding='utf-8')
        jobs[key] = dict(status='Done', url=f'/renders/{key}/reel.mp4')
    except ValueError as exc:
        jobs[key] = dict(error='Check fal history before retrying.' if motion else str(exc))
    except Exception as exc:
        print(f'{key} failed ({type(exc).__name__})', flush=True)
        jobs[key] = dict(error='Render failed. Check FFmpeg and available disk space.' +
                         (' Check fal history before retrying. Completed shots may be billed.' if motion else ''))
    finally:
        lock.release()


def build_cut(key, source, edit):
    try:
        if edit is None:
            info = local_cut.analyze(source)
            jobs[key] = dict(status='Done', clip=dict(info, source=key))
        else:
            local_cut.render(key, source, edit)
            jobs[key] = dict(status='Done', url=f'/cuts/{key}/reel.mp4')
    except Exception as exc:
        if edit is None:
            shutil.rmtree(source, ignore_errors=True)
        print(f'Local cut failed ({type(exc).__name__})', flush=True)
        jobs[key] = dict(error=str(exc) if isinstance(exc, ValueError) else
                         'Local edit failed. Check FFmpeg and disk space or try a shorter video.')
    finally:
        lock.release()


class Studio(BaseHTTPRequestHandler):
    def send_json(self, obj, status=200):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header('Content-type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def valid_host(self):
        port = self.server.server_port
        return self.headers.get('Host') in (f'127.0.0.1:{port}', f'localhost:{port}')

    def do_GET(self):
        if not self.valid_host():
            return self.send_error(403)
        path = urlsplit(self.path).path
        if path == '/api/status':
            return self.send_json(dict(ready=bool(os.getenv('FAL_KEY')), voice=voiceover.available()))
        if path == '/api/library':
            stories, issues = library()
            items = [dict(id=k, story=s, motion=bool(footage(k)), art=f'/art/{k}.png?v={p.stat().st_mtime_ns}' if has_art(p) else '')
                     for k, (s, p) in stories.items()]
            return self.send_json(dict(items=items, issues=issues, ready=bool(os.getenv('FAL_KEY')),
                                       voice=voiceover.available(), review=(DEST/'index.html').is_file(), localCut=True))
        if match := re.fullmatch(r'/api/clips/([0-9a-f]{32})', path):
            try:
                return self.send_json(local_cut.draft(match[1])[1])
            except (OSError, ValueError):
                return self.send_json(dict(error='Local video unavailable. Import it again.'), 404)
        if path.startswith('/api/jobs/'):
            return self.send_json(jobs.get(path.split('/')[-1], dict(error='Job unavailable.')))
        if path in ASSETS:
            file = WEB / ASSETS[path]
        elif path.startswith('/review/'):
            name = path[len('/review/'):] or 'index.html'
            allowed = {'index.html','review.css','review.js'}
            allowed.update(slug+ext for slug, _, _ in CUTS.values() for ext in ('.mp4','.jpg','.txt'))
            if name not in allowed or not has_art(DEST/name):
                return self.send_error(404)
            file = DEST/name
        elif match := re.fullmatch(r'/art/([a-z0-9-]+)\.png', path):
            file = library()[0].get(match[1], (None, None))[1]
            if not has_art(file):
                return self.send_error(404)
        elif re.fullmatch(r'/renders/[0-9a-f]{32}/reel\.mp4', path):
            file = ROOT / path[1:]
        elif match := re.fullmatch(r'/cuts/([0-9a-f]{32})/(reel\.mp4|strip\.jpg)', path):
            category = 'renders' if match[2] == 'reel.mp4' else 'drafts'
            file = local_cut.HOME / category / match[1] / match[2]
        else:
            return self.send_error(404)
        if not file.is_file():
            return self.send_error(404)
        types = {'.txt':'text/plain; charset=utf-8', '.jpg':'image/jpeg', '.mp4':'video/mp4', '.png':'image/png', '.js':'text/javascript',
                 '.json':'application/json', '.css':'text/css', '.svg':'image/svg+xml',
                 '.html':'text/html; charset=utf-8'}
        size = file.stat().st_size
        lo, hi = 0, size-1
        part = re.fullmatch(r'bytes=(\d+)-(\d*)', self.headers.get('Range', ''))
        if part:
            lo, hi = int(part[1]), min(hi, int(part[2] or hi))
            if lo > hi:
                return self.send_error(416)
        self.send_response(206 if part else 200)
        if part:
            self.send_header('Content-Range', f'bytes {lo}-{hi}/{size}')
        self.send_header('Content-Security-Policy', "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        if path.startswith('/cuts/'):
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Type', types[file.suffix])
        self.send_header('Content-Length', str(hi-lo+1))
        self.end_headers()
        with file.open('rb') as f:
            f.seek(lo)
            remaining = hi-lo+1
            try:
                while remaining and (chunk := f.read(min(remaining, 256*1024))):
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
            except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
                pass

    def start_cut(self, length):
        if not lock.acquire(False):
            return self.send_json(dict(error='Another import or render is running.'), 409)
        key = uuid.uuid4().hex
        try:
            if self.path == '/api/import':
                self.connection.settimeout(45)
                source = local_cut.receive(self.rfile, length, key)
                edit = None
                status = 'Finding a highlight'
            else:
                if not 0 < length < 64000:
                    raise ValueError('Invalid body length.')
                edit = json.loads(self.rfile.read(length))
                source = local_cut.validate(edit)
                status = 'Rendering vertical MP4'
            jobs[key] = dict(status=status)
            threading.Thread(target=build_cut, args=(key, source, edit), daemon=True).start()
        except Exception:
            lock.release()
            raise
        self.send_json(dict(key=key), 202)

    def do_POST(self):
        content_type = 'application/octet-stream' if self.path == '/api/import' else 'application/json'
        if (not self.valid_host() or self.path not in ('/api/render', '/api/pack', '/api/check', '/api/import', '/api/cut')
            or self.headers.get('Origin') != 'http://'+self.headers['Host']
            or self.headers.get('Content-Type') != content_type):
            return self.send_error(403)
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if self.path in ('/api/import', '/api/cut'):
                return self.start_cut(length)
            if not 0 < length < 64000:
                raise ValueError('Invalid body length.')
            d = json.loads(self.rfile.read(length))
            if self.path == '/api/check':
                return self.send_json(validate_story(d))
            if self.path == '/api/pack':
                return self.send_json(dict(text=prompt_pack(validate_story(d))))
            story, art = validate(d)
        except (ValueError, RecursionError) as exc:
            return self.send_json(dict(error=str(exc)), 400)
        except OSError:
            return self.send_json(dict(error='Cannot read or save the local file. Check disk space.'), 500)
        if not lock.acquire(False):
            return self.send_json(dict(error='Another render is running.'), 409)
        key = uuid.uuid4().hex
        jobs[key] = dict(status='Starting render')
        threading.Thread(target=build, args=(key, d, story, art), daemon=True).start()
        self.send_json(dict(key=key), 202)


if __name__ == '__main__':
    import argparse
    import webbrowser
    from urllib.request import urlopen

    parser = argparse.ArgumentParser(description='Run Devrani Studio on loopback.')
    launch = parser.add_mutually_exclusive_group()
    launch.add_argument('--review', action='store_true')
    launch.add_argument('--cut', action='store_true', help='Open the local video editor.')
    parser.add_argument('--port', type=int, default=PORT)
    options = parser.parse_args()
    PORT = options.port
    HOST = f'127.0.0.1:{PORT}'
    address = f'http://{HOST}' + ('/cut' if options.cut else '/review/')
    if options.review or options.cut:
        try:
            with urlopen(f'http://{HOST}/api/library', timeout=2) as response:
                running = ('localCut' if options.cut else 'review') in json.load(response)
        except (OSError, ValueError):
            running = False
        if running:
            webbrowser.open(address)
            raise SystemExit(0)
    server = ThreadingHTTPServer(('127.0.0.1', PORT), Studio)
    print(f'Devrani Studio at http://{HOST}', flush=True)
    if options.review or options.cut:
        webbrowser.open(address)
    server.serve_forever()
