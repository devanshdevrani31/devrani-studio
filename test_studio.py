import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from movie import DURATIONS, subtitles
from reels import EXAMPLE, WEB, footage, has_art, library, prompts, read_draft, validate_story
from studio import validate
from voiceover import schedule, caption_events


class ReelTests(unittest.TestCase):
    def setUp(self):
        self.story = read_draft(EXAMPLE)
        self.job = dict(source='finish-line', mode='preview', reference=True, story=self.story)

    def test_all_examples_illustrated(self):
        with patch('reels.DRAFTS', Path('unused/no-drafts')):
            stories, issues = library()
        self.assertFalse(issues)
        self.assertEqual(len(stories), 9)
        for key, (story, art) in stories.items():
            with self.subTest(key=key):
                self.assertTrue(has_art(art))
                shots = list(prompts(story))
                self.assertEqual(len(shots), 3)
                for text in shots[:2]:
                    self.assertIn('3D cartoon', text)
                self.assertIn('Photorealistic', shots[-1])
        self.assertEqual(DURATIONS, (2, 6, 2))

    def test_draft_discovery_and_isolation(self):
        with tempfile.TemporaryDirectory() as temp, patch('reels.DRAFTS', Path(temp)):
            root = Path(temp)
            (root/'my-story.json').write_text(json.dumps(self.story), encoding='utf-8')
            (root/'broken.json').write_text('{')
            (root/'invalid name.json').write_text('{}')
            (root/'my-story.mp4').write_bytes(b'local')
            stories, issues = library()
            self.assertEqual(len(issues), 2)
            self.assertEqual(stories['draft-my-story'][0], self.story)
            self.assertFalse(has_art(stories['draft-my-story'][1]))
            self.assertEqual(footage('draft-my-story'), root/'my-story.mp4')
            (root/'pair.json').write_text(json.dumps(self.story), encoding='utf-8')
            cartoon, ending = root/'pair.cartoon.mp4', root/'pair.reality.mp4'
            cartoon.touch()
            self.assertNotIn('draft-pair', library()[0])
            ending.touch()
            self.assertEqual(footage('draft-pair'), (cartoon, ending))
            (root/'pair.mp4').touch()
            with self.assertRaises(ValueError):
                footage('draft-pair')
            self.assertIsNone(footage('draft-../my-story'))
            self.assertIsNone(footage('unrelated'))
            self.assertTrue(footage('just-a-tap').is_file())

    def test_story_validation(self):
        for bad in [None, [], {}, dict(self.story, title=' '), dict(self.story, mood='bogus'),
                    dict(self.story, shots=['bad']*3), dict(self.story, shots=[['x'*61,'ok']]*3),
                    dict(self.story, shots=[['x','ok']]*2)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_story(bad)
        self.assertEqual(validate_story(dict(self.story, approve=True, source='/tmp')),self.story)

    def test_local_and_paid_separate(self):
        with patch.dict(os.environ, {'FAL_KEY':''}):
            self.assertEqual(validate(self.job), (self.story, EXAMPLE.with_suffix('.png')))
            with self.assertRaisesRegex(ValueError, 'FAL_KEY'):
                validate(dict(self.job, mode='motion', approve=True))
            with self.assertRaisesRegex(ValueError, 'reference'):
                validate(dict(self.job, source='../other'))
        with patch.dict(os.environ, {'FAL_KEY':'test'}):
            for value in (False, 1, 'true', None):
                with self.assertRaisesRegex(ValueError, 'Confirm'):
                    validate(dict(self.job, mode='motion', approve=value))
            validate(dict(self.job, mode='motion', approve=True))

    def test_caption_timing(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'captions.ass'
            demo = read_draft(WEB/'examples/just-a-tap.json')
            subtitles(path,[s[0] for s in demo['shots']],pool=True)
            lines = [line for line in path.read_text().splitlines() if line.startswith('Dialogue:')]
            self.assertEqual(len(lines), 4)
            self.assertTrue(lines[1].endswith('JUST A TAP.'))
            self.assertTrue(lines[2].endswith('TOO HARD!'))
            self.assertIn('0:00:08.18',lines[-1])
            subtitles(path,[r'{\pos(0,0)} hi','test','last'])
            self.assertNotIn(r'\pos(0,0)',path.read_text())

    def test_voice_options(self):
        for voice in ('off','duet','heart','michael'):
            self.assertEqual(validate_story(dict(self.story,voice=voice))['voice'],voice)
        with self.assertRaises(ValueError):
            validate_story(dict(self.story,voice='unknown'))
        with patch('studio.voiceover.available', return_value=False):
            with self.assertRaisesRegex(ValueError, 'Install the local voice files'):
                validate(dict(self.job,story=dict(self.story,voice='duet')))

    def test_duet_and_single_voice(self):
        words = ['Easy, okay?', 'Just a tap. Too hard!', 'Goodnight.']
        duet = schedule(words, 'duet', pool=True)
        self.assertEqual([v for _,_,v,_ in duet], ['af_heart','am_michael']*2)
        self.assertTrue(all(a < b <= c for (_,a,_,_), (b,c,_,_) in zip(duet,duet[1:])))
        self.assertGreaterEqual(duet[-1][0], 8)
        self.assertLessEqual(duet[-1][1], 10)
        self.assertEqual({v for _,_,v,_ in schedule(words,'heart',False)}, {'af_heart'})
        lines = list(caption_events([(8.2,9.3,9.9,r'{\pos(0,0)} final')],False))
        self.assertNotIn(r'\pos(0,0)',lines[0])
        self.assertIn('0:00:08.20',lines[0])
