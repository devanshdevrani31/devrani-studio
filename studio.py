"""Local-only Devrani Studio. Start with python studio.py."""
import json
import os
import re
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from movie import ROOT, animated_clip, assemble

PORT = 8788
HOST = f'127.0.0.1:{PORT}'
WEB = ROOT/'web'
OUT = ROOT/'renders'
ASSETS = {'/':'index.html','/studio.js':'studio.js','/studio.css':'studio.css',
          '/story.png':'story.png','/pilot.mp4':'pilot.mp4','/episodes.json':'episodes.json',
          '/avatar.png':'avatar.png'}
jobs = {}
lock = threading.Lock()


def validate(d):
    if not isinstance(d,dict) or d.get('mode') not in ('motion','preview'):
        raise ValueError('Choose an export mode.')
    for field, cap in [('captions',60),('prompts',2000)]:
        items = d.get(field)
        if not isinstance(items,list) or len(items)!=3 or any(
            not isinstance(v,str) or len(v)>cap or not v.strip() for v in items
        ):
            raise ValueError(f'Provide three {field}, up to {cap} characters each.')
    if d.get('mood') not in ('bounce','soft','silent') or type(d.get('reference')) is not bool:
        raise ValueError('Invalid settings.')
    if d['mode']=='preview' and not d['reference']:
        raise ValueError('Still preview uses the included pilot frames only.')
    if d['mode']=='motion':
        if not os.getenv('FAL_KEY'):
            raise ValueError('Set FAL_KEY on the server and restart Studio.')
        if d.get('approve') is not True:
            raise ValueError('Confirm the billed render first.')


def build(key, d):
    folder = OUT/key
    try:
        folder.mkdir(parents=True)
        motion = d['mode']=='motion'
        if motion:
            for i, prompt in enumerate(d['prompts']):
                jobs[key] = dict(status=f'Generating shot {i+1} of 3')
                animated_clip(folder,i,prompt,d['reference'])
        jobs[key] = dict(status='Mixing music and captions')
        assemble(folder,d['captions'],d['mood'],motion)
        jobs[key] = dict(status='Done',url=f'/renders/{key}/reel.mp4')
    except Exception as exc:
        print(f'{key} failed ({type(exc).__name__})',flush=True)
        jobs[key] = dict(error='Render failed. Check FFmpeg and available disk space.' +
                         (' Check fal history before retrying. Completed shots may be billed.' if d['mode']=='motion' else ''))
    finally:
        lock.release()


class Studio(BaseHTTPRequestHandler):
    def send_json(self,obj,status=200):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header('Content-type','application/json')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(data)

    def valid_host(self):
        return self.headers.get('Host') in (HOST,f'localhost:{PORT}')

    def do_GET(self):
        if not self.valid_host():
            return self.send_error(403)
        path = urlsplit(self.path).path
        if path=='/api/status':
            return self.send_json(dict(ready=bool(os.getenv('FAL_KEY'))))
        if path.startswith('/api/jobs/'):
            return self.send_json(jobs.get(path.split('/')[-1],dict(error='Job unavailable.')))
        if path in ASSETS:
            file = WEB/ASSETS[path]
        elif re.fullmatch('/renders/[0-9a-f]{32}/reel.mp4',path):
            file = ROOT/path[1:]
        else:
            return self.send_error(404)
        if not file.is_file():
            return self.send_error(404)
        types = {'.mp4':'video/mp4','.png':'image/png','.js':'text/javascript',
                 '.json':'application/json','.css':'text/css','.html':'text/html; charset=utf-8'}
        size = file.stat().st_size
        lo, hi = 0,size-1
        part = re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
        if part:
            lo,hi=int(part[1]),min(hi,int(part[2] or hi))
            if lo>hi:
                return self.send_error(416)
        self.send_response(206 if part else 200)
        if part:
            self.send_header('Content-Range',f'bytes {lo}-{hi}/{size}')
        self.send_header('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Type',types[file.suffix])
        self.send_header('Content-Length',str(hi-lo+1))
        self.end_headers()
        with file.open('rb') as f:
            f.seek(lo)
            try:
                self.wfile.write(f.read(hi-lo+1))
            except (ConnectionResetError,BrokenPipeError,ConnectionAbortedError):
                pass

    def do_POST(self):
        if (not self.valid_host() or self.path!='/api/render'
            or self.headers.get('Origin')!='http://'+self.headers['Host']
            or self.headers.get('Content-Type')!='application/json'):
            return self.send_error(403)
        try:
            length = int(self.headers.get('Content-Length','0'))
            if not 0 < length < 40000:
                raise ValueError('Invalid body length.')
            d = json.loads(self.rfile.read(length))
            validate(d)
        except ValueError as exc:
            return self.send_json(dict(error=str(exc)),400)
        if not lock.acquire(False):
            return self.send_json(dict(error='Another render is running.'),409)
        key = uuid.uuid4().hex
        jobs[key] = dict(status='Starting render')
        threading.Thread(target=build,args=(key,d),daemon=True).start()
        self.send_json(dict(key=key),202)


if __name__=='__main__':
    print(f'Devrani Studio at http://{HOST}', flush=True)
    ThreadingHTTPServer(('127.0.0.1',PORT),Studio).serve_forever()

