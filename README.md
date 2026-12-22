# Devrani Studio

A local, single-user editor for vertical shorts. [Play Just a tap](web/just-a-tap.mp4) for a finished example. The first eight seconds use cartoon animation. The last two switch to a realistic 3D render. Both shots are synthetic. The original stereo score includes the impacts and the roll into the pocket. Dialogue appears as captions.

## Run locally

Use Python 3.12 or 3.13. In PowerShell from the repository root, run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe studio.py
```

Open [Studio](http://127.0.0.1:8788). Keep this unauthenticated server on loopback. Studio prefers a system FFmpeg with libass, H.264 and AAC, and otherwise uses the imageio-ffmpeg binary. The separate Visiting Hours editor also needs ffprobe on PATH.

- Select a shot thumbnail to seek. Space toggles playback when the page has focus.
- Change a caption or soundtrack, then choose **Build local MP4**. Edits use the existing visuals. Changing the character, location or directions changes the generation prompts. The seven Rio episodes and **The finish line** include still artwork. The text-only preview uses caption cards.
- The browser stores edits per Reel. Use **Export** for an editable JSON backup, shot prompts, the post caption or an MP4. JSON contains text and score choices. Keep any associated artwork and motion source beside it.
- Storyboard rebuilds go to `renders/`. No generation or posting credentials are needed for local edits.

## Edit your own footage

On Windows, double-click **Open Video Editor.cmd** to start or reopen [the video editor](http://127.0.0.1:8789/cut). This shortcut uses port 8789 so you can keep a storyboard server open on 8788. You can also choose **Edit my video** in the updated Studio sidebar. Use the same browser, hostname and port to reopen browser edits.

1. Choose or drop one MP4 or MOV, or try the bundled Studio sample. Use 1 second to 5 minutes of footage, up to 512 MB. Studio decodes the file with local FFmpeg, samples motion and sound every tenth of a second and suggests a continuous highlight of up to 10 seconds. It favors activity and quieter cut points. Listen for clipped words, especially during continuous speech.
2. Play the automatic preview. Drag across the filmstrip to move the selection, or type the start and end in seconds for a 1–30 second edit. **Center crop** fills the vertical frame. **Fit full frame** adds dark padding to keep the whole picture. Use **Build local MP4** after changing the video settings.
3. **Keep original audio** preserves speech and ambience from the first audio track. Music is off by default and mixes quietly underneath if selected. **Mute original audio** removes that track. A silent source starts muted. Optional local Kokoro voices replace the original sound and require a 10-second cut with all three on-screen lines. See the voice setup below. The lines occupy the opening 20%, middle 60% and final 20% without narration.
4. Edit the starter post caption. Studio does not transcribe speech or interpret the scene. Play the rendered cut and check the approval box to unlock **Download MP4** and **Copy caption**. The download is the reviewed 1080 × 1920 H.264 file, with AAC when audio is enabled. Approval applies only to the current review. Nothing posts automatically.

The browser passes the selected bytes to the loopback server. The source copy, analysis and filmstrip stay in `%LOCALAPPDATA%\Devrani Studio\drafts\` on Windows. Each build has a separate folder in `%LOCALAPPDATA%\Devrani Studio\renders\`. On other platforms these folders are under `~/.local/share/Devrani Studio/`. These files stay outside the repository and persist until manually removed. Use an unsynced folder for downloaded MP4s if you want to keep those on the device too. The browser stores edit settings, filenames and post captions locally. **My videos** lists the 12 most recent edits. Clearing browser data loses that history and the settings. Keep your original footage.

## Voiceover cuts for Instagram

Open [Voiceover cuts](http://127.0.0.1:8788/review/) while Studio is running. On Windows, double-click **Open Voiceovers.cmd** to start it again. The local review folder is `renders/Instagram/`. Each voiced MP4 has its own post caption in a matching TXT file. The originals stay intact. **Just a tap** is fully animated. The other eight edits use timed illustrations with a separate realistic final image.

These nine 10-second cuts, their posters, captions and the offline gallery are included in this branch. Open `renders/Instagram/index.html` in a browser to play them after cloning. No voice model is needed for playback. Other drafts and new renders stay ignored by Git.

| Voiced MP4 | Visuals | Post text |
| --- | --- | --- |
| [Just a tap](renders/Instagram/just-a-tap.mp4) | 3D animation | [Caption](renders/Instagram/just-a-tap.txt) |
| [The finish line](renders/Instagram/the-finish-line.mp4) | Illustrated storyboard | [Caption](renders/Instagram/the-finish-line.txt) |
| [The torn jacket](renders/Instagram/the-torn-jacket.mp4) | Illustrated storyboard | [Caption](renders/Instagram/the-torn-jacket.txt) |
| [The second coffee](renders/Instagram/the-second-coffee.mp4) | Illustrated storyboard | [Caption](renders/Instagram/the-second-coffee.txt) |
| [The last seat](renders/Instagram/the-last-seat.mp4) | Illustrated storyboard | [Caption](renders/Instagram/the-last-seat.txt) |
| [The birthday order](renders/Instagram/the-birthday-order.mp4) | Illustrated storyboard | [Caption](renders/Instagram/the-birthday-order.txt) |
| [The extra tip](renders/Instagram/the-extra-tip.mp4) | Illustrated storyboard | [Caption](renders/Instagram/the-extra-tip.txt) |
| [The last slice](renders/Instagram/the-last-slice.mp4) | Illustrated storyboard | [Caption](renders/Instagram/the-last-slice.txt) |
| [The jacket returns](renders/Instagram/the-jacket-returns.mp4) | Illustrated storyboard | [Caption](renders/Instagram/the-jacket-returns.txt) |

### Regenerate the voices

The optional voice engine uses [Kokoro ONNX](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) locally. Set it up once in the project environment. From the repository root in PowerShell, run

```powershell
.\.venv\Scripts\python.exe -m pip install kokoro-onnx==0.6.1
New-Item -ItemType Directory -Force .venv\voice
$base = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0'
curl.exe -fL "$base/kokoro-v1.0.fp16.onnx" -o .venv\voice\kokoro-v1.0.fp16.onnx
curl.exe -fL "$base/voices-v1.0.bin" -o .venv\voice\voices-v1.0.bin
.\.venv\Scripts\python.exe review.py
```

In the editor, choose **Two voices**, **Heart** or **Michael** under Voiceover and build a local MP4. Speech follows the caption fields. With two voices, the first reads the hook, the second replies and the first asks a follow-up if the middle line contains two sentences. The second delivers the reveal. Long lines may need shortening. Music dips while a voice is speaking. The original source audio is replaced. There is no lip-sync pass.

For a single draft, use `python reels.py drafts/example.json --preview --voice duet`. For the nine review copies, `python review.py` skips existing MP4s and refreshes the review page. To revise one, move that MP4 to a backup location before rebuilding. Review each file, caption, and intended account before manually publishing. Nothing in this workflow uploads to Instagram or GitHub.

## Make another Reel in Codex

Open this repository in Codex. Use **Work with Codex** in the editor to prepare a brief, or try the following in chat.

> Use $devrani-reel to create a ten-second short about a coffee bean escaping the grinder. Animate the setup, switch to a realistic shot of the same bean at eight seconds, add music, then save an MP4 for local review.

The [project skill](.agents/skills/devrani-reel/SKILL.md) guides writing, production and review. Codex does the creative work in the chat. The website reads the resulting files locally. It never needs a session token. New animation requires actual footage or a renderer. A text brief alone gives you an editable storyboard.

1. Save a draft as `drafts/<slug>.json` using [this example](web/examples/finish-line.json). Slugs begin with a lowercase ASCII letter or digit and use at most 63 lowercase letters, digits or hyphens.
2. Optionally add `<slug>.png`, a horizontal strip with equal-width hook, build and reveal frames. For motion, provide `<slug>.cartoon.mp4` and `<slug>.reality.mp4`. Studio takes the first eight seconds of the animation and two seconds of the realistic shot. Alternatively, supply one `<slug>.mp4` with the cut already made. Studio uses the first ten seconds, replacing the source audio with your chosen score.
3. Run `python reels.py drafts/<slug>.json --preview` using the project environment. This validates the draft and creates a fresh directory with an MP4, prompt pack and caption. Omit `--preview` for validation only.
4. Refresh Studio, select **My drafts**, and review the edit. If you have existing browser edits, export them before restoring a revised source draft. Private drafts and renders are ignored by Git.

## Rebuild the motion demo

The [scene](animation/table.cpp) is an original CPU ray tracer. It animates the camera, facial expressions, collision and rolling eight ball at 24 fps. [The mixer](soundtrack.py) synthesizes Side Pocket at 120 BPM. The bundled [clean clip](web/table.mp4) is 720 × 1280. The final captioned MP4 is scaled to 1080 × 1920. To remix without a compiler use `python animation/render.py`.

To rebuild the scene, compile with a C++17 compiler and pass the binary to the render script. For example, with Zig installed on Windows, run

```powershell
New-Item -ItemType Directory -Force renders
zig c++ -std=c++17 -O3 -ffast-math -fno-exceptions -fno-rtti -nostdlib++ animation/table.cpp -o renders/pool.exe
python animation/render.py --binary renders/pool.exe --width 720 --samples 6 --workers 8
```

The rebuild refreshes the bundled media. Use `--width 1080` for native 1080 × 1920 sampling. The [artwork prompts](web/boards/prompts.md) document how the additional still boards were made.

Run `python -m unittest discover -v` for the local tests. The publishing tests use mocks. No uploads or billed renders are part of the test suite.

## Optional paid motion

For new AI footage, set a personal FAL_KEY in the local server environment before starting. **Generate motion** prepares a paid MiniMax render. Check the linked model rate and review the prompts first. Each confirmed render sends three prompts and, if enabled, three reference frames to fal. The reference setting only affects paid generation. Check provider history before retrying an interrupted request.

## Dialogue pilot · Visiting Hours

For animated dialogue, select episode 1 and **paid-kling-dialogue** in Make a Reel. This is a separate story from the still example. The workflow submits two [Kling Standard](https://fal.ai/models/fal-ai/kling-video/v3/standard/text-to-video/api) requests with sound using FAL_KEY. Check current rates for 13 generated seconds before submitting. It keeps ten cartoon seconds and two realistic seconds. It retains native voices and ambience. Review the wording, timing and character continuity before posting. The edit adds dialogue captions only. Use the platform's AI disclosure controls and keep the disclosure in the post caption.

Alternatively use [the Higgsfield shot sheet](Visiting%20Hours/Higgsfield.txt) to produce the two clips, save them as cartoon.mp4 and reality.mp4 in Visiting Hours, then run `python visiting_hours.py` for local editing. Add your own licensed music.wav there before running or choose a song in Instagram. Music is optional. No keys are needed to edit existing clips.

## Remote production

1. In GitHub Settings → Secrets and variables → Actions, add a personal FAL_KEY for motion. Never put credentials in the repository, workflow inputs, prompts or chat. Use only accounts you control and are authorized to use. GitHub and providers keep activity records. Limit repo write access to people you trust with the secrets.
2. In Actions → Make a Reel, select main, any Rio episode and pilot to test without video charges. The paid-motion choice generates three clips. Cloud jobs read web/episodes.json from the repo. Commit any changes there first. Local browser drafts do not sync. GitHub runner usage may be billed.
3. Download the reel artifact within seven days. Check both the MP4 and caption.txt, character continuity, disclosure, and music. Save the numeric run ID from the URL. No automatic posting occurs.
4. To publish, create a dedicated [Upload-Post profile](https://app.upload-post.com/manage-users) and connect just the intended Instagram account. Set UPLOAD_POST_API_KEY and UPLOAD_POST_PROFILE as repository secrets. The latter is the Upload-Post profile name. Check its linked account before every publish. This API setup is independent of the chat plugin.
5. Under Actions → Publish reviewed Reel, supply the successful render run ID and type PUBLISH. This sends that artifact to the connected Instagram account. If status is uncertain, check the dashboard and Instagram before retrying. Never re-run a billed generation or publish blindly.

[fal image to video](https://fal.ai/models/minimax/h3-max-turbo/image-to-video/api) and [text to video](https://fal.ai/models/minimax/h3-max-turbo/text-to-video/api) provide the model details. Check the current rates before rendering. [Upload API](https://docs.upload-post.com/api/upload-video/) · [Status API](https://docs.upload-post.com/api/upload-status/).

## Creative notes

The [pizza preview](https://www.instagram.com/nateassets/reel/DhHwed6A2U5/) starts on a moving cutter. One slice for eight people sounds absurd until the rest of the team appears. The [car wash preview](https://www.instagram.com/nateassets/reel/DhHCrFRgU1W/) shows a bucket tipping over a clean hood. The kids want to earn their pay, giving the customer a reason to make a mess. Both use a shouted interruption, short centered words, rapid back-and-forth and a rising male vocal when dialogue drops out. Instagram displayed Original audio. The public previews looped before a full ending could be verified.

Our edit starts with an apparent mistake, delays the explanation, then cuts to a realistic AI detail at eight seconds. Keep the same prop across that cut. The score pulls back before the reveal and resolves on the close-up. For a dialogue version record an original two-voice exchange over the first six seconds and lower music behind it.

Post one reviewed story per day. After 24 hours record watch time, shares per thousand views, profile visits and follows. Compare the jacket and cup episodes as object hooks, train and bakery episodes as dialogue hooks. Repeat a strong premise with a different object before drawing conclusions. Pitch custom shorts first, then offer reusable templates. Test paid credits only after measuring actual generation costs including failed takes.

The extras folder contains a separate cat-led pilot. Never publish drafts as real events. Verify the destination and current platform disclosure tools before publishing.


## Schedule a reviewed week

Enter one to seven reviewed Make a Reel run IDs separated by commas without spaces in Publish reviewed Reel. Fill start_utc with a future UTC timestamp in YYYY-MM-DDTHH:MM:SSZ format. For example, 17:00 UTC means 5 PM UTC. Each successive video is scheduled 24 hours later. Blank time permits just one immediate publish. Type PUBLISH only after checking the linked profile and all files. If a batch stops partway through, check the Upload-Post calendar before retrying. Accepted schedules run on Upload-Post after GitHub finishes. No laptop or scheduled GitHub runner is needed. A scheduled job is not proof of publication.
