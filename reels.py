"""Story format shared by Codex drafts, Studio and the offline renderer."""
import argparse
import json
from pathlib import Path
import re
import tempfile

from movie import ROOT, ART, DURATIONS, assemble
from voiceover import MODES

WEB = ROOT / 'web'
DRAFTS = ROOT / 'drafts'
EXAMPLE = WEB / 'examples/finish-line.json'
SLUG = re.compile(r'[a-z0-9][a-z0-9-]{0,62}')
RIO = ('Rio, a fictional 26-year-old man with warm brown skin, wavy black hair, '
       'a black tee and thin silver chain')
BEATS = ('Hook', 'Build', 'Reveal')
LIMITS = {'title': 60, 'cat': 350, 'place': 350, 'post': 2200}


def check_text(value, label, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f'{label} needs 1–{limit} characters.')


def validate_story(story):
    if not isinstance(story, dict):
        raise ValueError('Expected one Reel object.')
    for field, limit in LIMITS.items():
        check_text(story.get(field), field.capitalize(), limit)
    if story.get('mood') not in ('bounce', 'soft', 'silent', 'groove'):
        raise ValueError('Choose groove, bounce, soft or silent.')
    shots = story.get('shots')
    if not isinstance(shots, list) or len(shots) != 3:
        raise ValueError('Include exactly three shots.')
    for beat, shot in zip(BEATS, shots):
        if not isinstance(shot, list) or len(shot) != 2:
            raise ValueError(f'{beat} needs a caption and direction.')
        check_text(shot[0], f'{beat} caption', 60)
        check_text(shot[1], f'{beat} direction', 480)
    # Keep server-side paths, approval and browser metadata out of the draft.
    clean = {field: story[field] for field in (*LIMITS, 'shots', 'mood')}
    if 'voice' in story:
        if story['voice'] not in MODES:
            raise ValueError('Choose a supported voiceover.')
        clean['voice'] = story['voice']
    return clean


def read_draft(path):
    if path.is_symlink() or path.stat().st_size > 64000:
        raise ValueError('Use a regular JSON file up to 64 KB.')
    return validate_story(json.loads(path.read_text(encoding='utf-8-sig')))


def episode(number, row):
    title, place, *shots = row
    return validate_story(dict(title=title, cat=RIO, place=place, shots=shots, mood='bounce',
        post=f'{shots[0][0]} 🎬\nRio • Episode {number}\nAn original AI story, including the realistic ending.'))


def episode_art(number):
    return ART if number == 1 else WEB / f'boards/{number}.png'


def library():
    """Only enumerate local drafts and artwork associated with known stories."""
    rows = json.loads((WEB / 'episodes.json').read_text(encoding='utf-8'))
    demo = WEB / 'examples/just-a-tap.json'
    stories = {'just-a-tap': (read_draft(demo), demo.with_suffix('.png'))}
    stories['finish-line'] = (read_draft(EXAMPLE), EXAMPLE.with_suffix('.png'))
    stories.update({f'ep-{i}': (episode(i, row), episode_art(i)) for i, row in enumerate(rows, 1)})
    issues = []
    for path in sorted(DRAFTS.glob('*.json')):
        try:
            if not SLUG.fullmatch(path.stem):
                raise ValueError('Use up to 63 lowercase letters, digits or hyphens.')
            draft_footage(path)
            stories['draft-' + path.stem] = (read_draft(path), path.with_suffix('.png'))
        except (ValueError, OSError, RecursionError) as error:
            issues.append(f'{path.name} — {error}')
    return stories, issues


def has_art(path):
    return path is not None and path.is_file() and not path.is_symlink()


def draft_footage(path):
    pair = (path.with_suffix('.cartoon.mp4'), path.with_suffix('.reality.mp4'))
    single = path.with_suffix('.mp4')
    if any(map(has_art, pair)):
        if not all(map(has_art, pair)):
            raise ValueError('Include both .cartoon.mp4 and .reality.mp4.')
        if has_art(single):
            raise ValueError('Use one combined MP4 or a pair of clips.')
        return pair
    return single if has_art(single) else None


def footage(source):
    if source == 'just-a-tap':
        return WEB / 'table.mp4'
    if source.startswith('draft-') and SLUG.fullmatch(source[6:]):
        path = (DRAFTS / source[6:]).with_suffix('.json')
        if has_art(path):
            return draft_footage(path)
    return None


def prompts(story):
    for i, (_, direction) in enumerate(story['shots']):
        style = ('Photorealistic handheld phone footage in natural light. Avoid identifiable faces.'
                 if i == 2 else 'Expressive cinematic 3D cartoon. ' + story['cat'] + '.')
        yield f"{style} Setting: {story['place']}. {direction} One continuous vertical 9:16 shot, no lettering or watermarks."


def prompt_pack(story):
    parts = [story['title']]
    for name, duration, shot, prompt in zip(BEATS, DURATIONS, story['shots'], prompts(story)):
        parts.append(f'{name} · {duration}s\n{prompt}\nCaption — {shot[0]}')
    parts.extend(['Score — ' + story['mood'], story['post']])
    return '\n\n'.join(parts) + '\n'


def preview(story, art, output, clip=None):
    output.mkdir(exist_ok=True, parents=True)
    (output / 'prompts.txt').write_text(prompt_pack(story), encoding='utf-8')
    (output / 'caption.txt').write_text(story['post'], encoding='utf-8')
    assemble(output, [s[0] for s in story['shots']], story['mood'], art=art, clip=clip,
             voice=story.get('voice','off'))


def main():
    parser = argparse.ArgumentParser(description='Check a Studio draft or make a local edit.')
    parser.add_argument('draft', type=Path)
    parser.add_argument('--voice', choices=MODES, help='Read the on-screen lines locally.')
    parser.add_argument('--preview', action='store_true', help='Write a local MP4, caption and prompt pack.')
    args = parser.parse_args()
    try:
        story = read_draft(args.draft)
        if args.voice:
            story['voice'] = args.voice
        clip = draft_footage(args.draft.absolute())
    except (ValueError, OSError, RecursionError) as error:
        parser.error(str(error))
    art = args.draft.absolute().with_suffix('.png')
    illustrated = has_art(art)
    if args.draft.resolve() == WEB/'examples/just-a-tap.json':
        clip = footage('just-a-tap')
    mode = 'motion' if clip else 'illustrated' if illustrated else 'caption cards'
    print(f"Valid · {story['title']} · 3 shots · {sum(DURATIONS)}s · {mode}")
    if args.preview:
        (ROOT / 'renders').mkdir(exist_ok=True)
        output = Path(tempfile.mkdtemp(prefix='preview-', dir=ROOT / 'renders'))
        preview(story, art if illustrated else None, output, clip)
        print(output / 'reel.mp4')


if __name__ == '__main__':
    main()
