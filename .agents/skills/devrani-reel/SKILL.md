---
name: devrani-reel
description: Create or revise an editable ten-second Devrani Studio Reel from a brief, with a cartoon setup, a two-second realistic ending and a local review MP4. Use for new stories, shot planning, storyboard artwork or an original motion short in this repo.
---

# Make a Devrani Reel

Work in the repository containing `studio.py`. Check the user's brief and the existing titles in `web/episodes.json` before writing. Keep new work in `drafts/<slug>.json` using a fresh lowercase slug. When revising, preserve prior versions unless asked to replace one. Browser edits are local, so take a JSON export as input for revisions to an unsynced browser draft.

## Story pass

Use `web/examples/finish-line.json` as the schema. Write only title (60 characters), cat (the cast, 350), place (350), three shots as [caption, direction] pairs (60 and 480), mood (groove, bounce, soft or silent) and post (2200). Include an accurate fiction and AI disclosure when appropriate. Keep the action readable at phone size.

- Hook, 0–2 seconds. Start mid-action on a concrete object.
- Build, 2–8 seconds. Change what the viewer expects. Keep a prop or gesture visible at the cut.
- Reveal, 8–10 seconds. Cut straight to a separate realistic shot. Show the consequence without explaining it. Distinguish a render from documentary footage.

## Production pass

Validate with `python reels.py drafts/<slug>.json`. For an illustrated board, use available image generation or supplied artwork and save a PNG with the same basename. Use a single landscape strip of three equal vertical panels, without lettering, gutters or borders. Keep subjects in the center of each panel for a 9:16 crop. Reference Rio from web/story.png only if relevant. Without artwork the preview uses colored caption cards.

For actual motion, create `<slug>.cartoon.mp4` (at least eight seconds) and `<slug>.reality.mp4` (at least two seconds) next to the JSON. Studio joins them automatically at eight seconds. Alternatively use one assembled `<slug>.mp4`. See `animation/table.cpp` and `animation/render.py` for the local example. Keep footage free of burned-in subtitles. The editor replaces source audio. A timed still board is a storyboard, never a finished animation. No provider spending, posting or pushing follows from the brief alone.

## Review pass

For spoken English, use the optional local model described in README.md. Set `voice` to `duet`, `heart`, or `michael` in the draft or pass it to the CLI with `--voice`. Use `off` for the original music-only mode. Two voices alternate across the hook, two short middle sentences and the reveal. Check the narration and mix by listening. The review library in `renders/Instagram/` contains the separate post captions and voiced MP4s.

Run `python reels.py drafts/<slug>.json --preview`. Inspect the frames around the cut, check the last shot, duration and audio, and deliver the MP4 path with the editable source and `http://127.0.0.1:8788/#draft-<slug>`. Start `python studio.py` locally if needed. Mention exactly which visuals move and whether the score is generated. Leave the project local for playback review unless the user approves an external action.
