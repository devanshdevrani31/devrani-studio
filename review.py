"""Produce a local review library of the nine illustrated and animated shorts."""
from pathlib import Path
from html import escape
import json
import shutil
import tempfile

from movie import ROOT, assemble, run
from reels import library, footage

DEST = ROOT / 'renders/Instagram'
# The opening voice asks a follow-up during the build. The second voice gets the reveal.
CUTS = {
    'just-a-tap': ('just-a-tap', None, '“Just a tap,” he said. 🎱'),
    'finish-line': ('the-finish-line', [
        'The race is over!', "Wait, one's still coming. Why's the tape so low?", 'New record!'
    ], 'Everyone went home before the fastest lap. 🐾'),
    'ep-1': ('the-torn-jacket', [
        "Hey, that's brand new!", 'Hold this side for me. For a cardboard box?', 'Look inside.'
    ], 'A torn jacket. A dry kitten. Worth it. 🧥'),
    'ep-2': ('the-second-coffee', [
        'You ordered twelve?', 'For everyone outside. You know them all?', 'Their bus broke down.'
    ], 'Twelve coffees for twelve strangers. ☕'),
    'ep-3': ('the-last-seat', [
        "You can't save that seat!", "She missed her train. Three trains ago?", 'There she is.'
    ], 'He waited for the green hat to match the scarf. 🚉'),
    'ep-4': ('the-birthday-order', [
        'Eighty candles?', 'One for each year. How will they fit?', 'Look outside.'
    ], 'She baked every birthday cake on the block. Tonight the whole block showed up. 🎂'),
    'ep-5': ('the-extra-tip', [
        'You forgot your change!', 'Keep it for repairs. You have a bike?', 'Fix the next one.'
    ], 'A stranger paid for the next repair. Pass it on. 🚲'),
    'ep-6': ('the-last-slice', [
        'Cut it in half?', 'Make it twelve pieces. Who else is coming?', 'The night shift.'
    ], 'One sandwich. Twelve people still on the clock. 🥪'),
    'ep-7': ('the-jacket-returns', [
        'Remember this jacket?', 'Who stitched it up? The whole street helped.', 'Even you?'
    ], 'He gave up his jacket for a kitten. The neighborhood gave it back. 🧵'),
}


def caption(key):
    detail = ('Original 3D animation with AI voices. The ending is a 3D render.'
              if key == 'just-a-tap' else
              'A fictional story with AI-generated illustrations and voices, including the realistic final image.')
    return CUTS[key][2] + '\n\n' + detail


def export(key, story, art):
    slug, words, _ = CUTS[key]
    captions = words or [shot[0] for shot in story['shots']]
    folder = Path(tempfile.mkdtemp(prefix=slug+'-',dir=ROOT/'renders'))
    assemble(folder, captions, story['mood'], art=art, clip=footage(key), voice='duet')
    run(['-ss', '0.68', '-i', 'reel.mp4', '-frames:v', '1', '-vf', 'scale=360:640',
         '-q:v', '3', 'cover.jpg'],folder)
    (folder/'caption.txt').write_text(caption(key),encoding='utf-8')
    (folder/'edit.json').write_text(json.dumps(dict(story,voice='duet',post=caption(key),
        shots=[[line, shot[1]] for line,shot in zip(captions,story['shots'])]),
        ensure_ascii=False,indent=2),encoding='utf-8')
    for src, ext in [('cover.jpg','.jpg'),('caption.txt','.txt'),('reel.mp4','.mp4')]:
        shutil.copyfile(folder/src,DEST/(slug+ext))
    print(f'{slug} ready · {folder.name}',flush=True)


def review_page():
    stories, _ = library()
    items = []
    for key, (slug, _, _) in CUTS.items():
        if not (DEST/(slug+'.mp4')).is_file():
            continue
        title = escape(stories[key][0]['title'])
        kind = '3D animation' if key == 'just-a-tap' else 'Illustrated stills'
        items.append(f'<a href="{slug}.mp4" class="item" data-slug="{slug}" data-title="{title}" '
                     f'data-caption="{escape(caption(key))}" data-kind="{kind}">'
                     f'<img src="{slug}.jpg" alt=""><span>{title}<em>{kind}</em></span></a>')
    template = (ROOT/'web/review.html').read_text(encoding='utf-8')
    for name in ['review.js','review.css']:
        shutil.copyfile(ROOT/'web'/name,DEST/name)
    (DEST/'index.html').write_text(template.replace('<!-- items -->','\n'.join(items)),encoding='utf-8')


def main():
    DEST.mkdir(parents=True,exist_ok=True)
    stories, _ = library()
    for key in CUTS:
        if not (DEST/(CUTS[key][0]+'.mp4')).exists():
            export(key,*stories[key])
    review_page()


if __name__ == '__main__':
    main()
