import unittest
from unittest.mock import patch
from datetime import datetime, timezone, timedelta
from pathlib import Path
import tempfile
from remote import schedule, deliver


class RemoteTests(unittest.TestCase):
    def test_bad_input(self):
        for ids, start in [(['1','2'],''),(['1','1'],''),(['x'],''),(['1'],'2020-01-01T00:00:00Z')]:
            with self.assertRaises(ValueError):
                schedule(ids,start)

    def test_daily(self):
        self.assertEqual(schedule(['1'],''),[None])
        d = datetime.now(timezone.utc)+timedelta(days=2)
        dates = [(d+timedelta(days=i)).strftime('%Y-%m-%dT%H:%M:%SZ') for i in range(7)]
        self.assertEqual(schedule(list('1234567'),dates[0]),dates)

    @patch('remote.requests.post')
    def test_queue(self, post):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            (path/'reel.mp4').write_bytes(b'test')
            (path/'caption.txt').write_text('Caption')
            post.return_value.status_code=202
            post.return_value.json.return_value={'job_id':'example'}
            deliver(path,'2030-01-01T00:00:00Z','profile','fake')
            payload=post.call_args.kwargs['data']
            self.assertEqual(payload['platform[]'],'instagram')
            self.assertIn('scheduled_date',payload)
            self.assertNotIn('async_upload',payload)
