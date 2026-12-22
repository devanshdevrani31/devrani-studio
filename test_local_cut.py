import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import patch

import numpy as np

import local_cut
from movie import ROOT, run
import studio


class CutTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        home = patch.object(local_cut, 'HOME', self.root)
        home.start()
        self.addCleanup(home.stop)
        self.key = '1' * 32
        self.edit = dict(source=self.key, start=25, end=39, audio='original', music='silent',
                         frame='fill', lines=['', '', ''])

    def test_select_activity_and_keep_padding(self):
        still = np.zeros(250)
        active = still.copy()
        active[120:180] = .25
        self.assertEqual(local_cut.suggest(still, active), (115, 185))
        self.assertEqual(local_cut.suggest(active * 50, still), (115, 185))
        self.assertEqual(local_cut.suggest(still, still), (0, 100))
        self.assertEqual(local_cut.suggest(still[:34], still[:34]), (0, 34))
        active[100:230] = .25
        active[120:122] = active[220:222] = 0
        start, end = local_cut.suggest(still, active)
        self.assertEqual(end-start, 100)
        self.assertTrue(120 <= start <= 122)

    def test_import_bounds_and_partial_cleanup(self):
        for size in (-1, 0, 50, local_cut.MAX_BYTES + 1):
            with self.assertRaises(ValueError):
                local_cut.receive(io.BytesIO(b''), size, self.key)
            self.assertFalse((self.root / 'drafts' / self.key).exists())

    def test_edit_validation(self):
        folder = self.root / 'drafts' / self.key
        folder.mkdir(parents=True)
        (folder / 'source.mp4').touch()
        (folder / 'analysis.json').write_text(json.dumps(dict(duration=500, audio=False)))
        edit = dict(self.edit, audio='mute')
        self.assertEqual(local_cut.validate(edit), folder / 'source.mp4')
        for change in (dict(source='../other'), dict(source='web/table.mp4'), dict(start=True),
                       dict(start=25.2), dict(end=24), dict(end=30), dict(end=326), dict(end=501),
                       dict(audio='original'), dict(audio='unknown'), dict(frame='stretch'),
                       dict(music='../song'), dict(lines=['a']*4), dict(lines=['x'*61]*3)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                local_cut.validate(dict(edit, **change))
        with patch('local_cut.voiceover.available', return_value=True):
            with self.assertRaisesRegex(ValueError, '10-second'):
                local_cut.validate(dict(edit, audio='heart'))
            local_cut.validate(dict(edit, audio='heart', end=125, lines=['One', 'Two', 'End']))

    def test_loopback_api_guards(self):
        server = studio.ThreadingHTTPServer(('127.0.0.1', 0), studio.Studio)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        host = f'127.0.0.1:{server.server_port}'
        headers = {'Origin':'http://' + host, 'Content-Type':'application/octet-stream'}

        def status(method, path, **changes):
            conn = HTTPConnection(host, timeout=5)
            try:
                conn.request(method, path, b'{}', {**headers, **changes})
                return conn.getresponse().status
            finally:
                conn.close()

        self.assertEqual(status('POST', '/api/import', Origin='https://invalid.example'), 403)
        self.assertEqual(status('POST', '/api/import', Host='invalid.example'), 403)
        self.assertEqual(status('POST', '/api/import', **{'Content-Type':'text/plain'}), 403)
        self.assertEqual(status('POST', '/api/cut', **{'Content-Type':'application/json'}), 400)
        self.assertEqual(status('GET', f'/cuts/{self.key}/source.mp4'), 404)
        self.assertEqual(status('GET', '/cuts/../reel.mp4'), 404)
        self.assertFalse(studio.lock.locked())

    def test_original_sound_matches_trimmed_studio_sample(self):
        path = ROOT / 'web' / 'just-a-tap.mp4'
        with path.open('rb') as stream:
            folder = local_cut.receive(stream, path.stat().st_size, self.key)
        info = local_cut.analyze(folder)
        self.assertEqual(info, dict(duration=100, start=0, end=100, audio=True))
        self.assertTrue((folder / 'strip.jpg').is_file())
        local_cut.render(self.key, local_cut.validate(self.edit), self.edit)
        rendered = self.root / 'renders' / self.key / 'reel.mp4'

        def pcm(file, offset):
            raw = run(['-ss', offset, '-i', str(file), '-t', '1.3', '-vn', '-ac', '1', '-ar', '16000',
                       '-f', 's16le', 'pipe:1'], self.root)
            return np.frombuffer(raw, '<i2')

        original = pcm(path, '2.5')
        result = pcm(rendered, '0')
        self.assertGreater(np.corrcoef(original, result)[0, 1], .95)

    def test_landscape_silent_sample_with_idle_lead(self):
        folder = self.root / 'drafts' / self.key
        folder.mkdir(parents=True)
        run(['-i', str(ROOT/'web/table.mp4'), '-vf', 'scale=180:320,transpose=1,tpad=start_mode=clone:start_duration=6',
             '-an', '-c:v', 'libx264', '-preset', 'veryfast', 'source.mp4'], folder)
        info = local_cut.analyze(folder)
        self.assertFalse(info['audio'])
        self.assertGreater(info['start'], 45)
        self.assertLessEqual(info['end'] - info['start'], 100)
        edit = dict(self.edit, audio='mute', frame='fit', lines=['Test', '', ''])
        local_cut.render(self.key, local_cut.validate(edit), edit)
        rendered = self.root / 'renders' / self.key / 'reel.mp4'
        raw = run(['-i', str(rendered), '-vf', 'scale=27:48,format=gray', '-f', 'rawvideo', 'pipe:1'], self.root)
        frames = np.frombuffer(raw, 'u1').reshape(-1, 48, 27)
        self.assertEqual(len(frames), 42)
        self.assertLess(frames[0, :8].std(), 2)
        self.assertGreater(frames[0, 20:28].std(), 10)
