# Devrani Studio

## Dialogue pilot · Visiting Hours

For actual animated dialogue, select episode 1 and **paid-kling-dialogue** in Make a Reel. This is a separate story from the still example. The workflow submits two [Kling Standard](https://fal.ai/models/fal-ai/kling-video/v3/standard/text-to-video/api) requests with sound using FAL_KEY. At $0.126 per second, 13 generated seconds cost about $1.64 before retries. It keeps ten cartoon seconds and two realistic seconds. It retains native voices and ambience. Review the wording, timing and character continuity before posting. The edit adds dialogue captions only. Use the platform's AI disclosure controls and keep the disclosure in the post caption.

Alternatively use [the Higgsfield shot sheet](Visiting%20Hours/Higgsfield.txt) to produce the two clips, save them as cartoon.mp4 and reality.mp4 in Visiting Hours, then run `python visiting_hours.py` for local editing. Add your own licensed music.wav there before running or choose a song in Instagram. Music is optional. No keys are needed to edit existing clips. The local browser editor below still uses the original silent model and the still fallback.

A local, single-user Reel editor and two manual GitHub workflows. Rio is fictional. The sample is a timed storyboard with original music and captions. Full character motion requires a paid generation provider. No voice track, customer accounts, billing or public hosting are included.

## Local editor

Use Python 3.12 or 3.13, FFmpeg with libass and H.264, and the dependencies in requirements.txt.

```powershell
python -m pip install -r requirements.txt
python studio.py
```

Open http://127.0.0.1:8788. Edit the three shots, adjust the score and save the MP4. Browser storage holds edits per episode. Rebuild preview changes the captions and music on episode one's fixed artwork. Other stories need generated video or an exported prompt pack. The preview button does not animate the character. For motion, provide a personal FAL_KEY through the local server environment before starting. Confirm the price before each request. The server sends prompts and optionally the pilot frames to fal. Generated shots stay in renders/. Do not expose this unauthenticated local server to the internet.

## Remote production

1. In GitHub Settings → Secrets and variables → Actions, add a personal FAL_KEY for motion. Never put credentials in the repository, workflow inputs, prompts or chat. Use only accounts you control and are authorized to use. GitHub and providers keep activity records. Limit repo write access to people you trust with the secrets.
2. In Actions → Make a Reel, select main, episode 1 and pilot to test without video charges. The paid-motion choice generates three clips. Cloud jobs read web/episodes.json from the repo. Commit any changes there first. Local browser drafts do not sync. GitHub runner usage may be billed.
3. Download the reel artifact within seven days. Check both the MP4 and caption.txt, character continuity, disclosure, and music. Save the numeric run ID from the URL. No automatic posting occurs.
4. To publish, create a dedicated [Upload-Post profile](https://app.upload-post.com/manage-users) and connect just the intended Instagram account. Set UPLOAD_POST_API_KEY and UPLOAD_POST_PROFILE as repository secrets. The latter is the Upload-Post profile name. Check its linked account before every publish. This API setup is independent of the chat plugin.
5. Under Actions → Publish reviewed Reel, supply the successful render run ID and type PUBLISH. This sends that artifact to the connected Instagram account. If status is uncertain, check the dashboard and Instagram before retrying. Never re-run a billed generation or publish blindly.

[fal image to video](https://fal.ai/models/minimax/h3-max-turbo/image-to-video/api) and [text to video](https://fal.ai/models/minimax/h3-max-turbo/text-to-video/api) listed $0.04 per generated second at 768p when checked. Ten seconds would cost about $0.40 before overruns, retries and other services. [Upload API](https://docs.upload-post.com/api/upload-video/) · [Status API](https://docs.upload-post.com/api/upload-status/).

## Creative notes

The [pizza preview](https://www.instagram.com/nateassets/reel/DhHwed6A2U5/) starts on a moving cutter. One slice for eight people sounds absurd until the rest of the team appears. The [car wash preview](https://www.instagram.com/nateassets/reel/DhHCrFRgU1W/) shows a bucket tipping over a clean hood. The kids want to earn their pay, giving the customer a reason to make a mess. Both use a shouted interruption, short centered words, rapid back-and-forth and a rising male vocal when dialogue drops out. Instagram displayed Original audio. The public previews looped before a full ending could be verified.

Our edit starts with an apparent mistake, delays the explanation, then cuts to a realistic AI detail at eight seconds. Keep the same prop across that cut. The score pulls back before the reveal and resolves on the close-up. For a dialogue version record an original two-voice exchange over the first six seconds and lower music behind it.

Post one reviewed story per day. After 24 hours record watch time, shares per thousand views, profile visits and follows. Compare the jacket and cup episodes as object hooks, train and bakery episodes as dialogue hooks. Repeat a strong premise with a different object before drawing conclusions. Pitch custom shorts first, then offer reusable templates. Test paid credits only after measuring actual generation costs including failed takes.

The extras folder contains a separate cat-led pilot. Never publish drafts as real events. Verify the destination and current platform disclosure tools before publishing.


## Schedule a reviewed week

Enter one to seven reviewed Make a Reel run IDs separated by commas without spaces in Publish reviewed Reel. Fill start_utc with a future UTC timestamp in YYYY-MM-DDTHH:MM:SSZ format. For example, 17:00 UTC means 5 PM UTC. Each successive video is scheduled 24 hours later. Blank time permits just one immediate publish. Type PUBLISH only after checking the linked profile and all files. If a batch stops partway through, check the Upload-Post calendar before retrying. Accepted schedules run on Upload-Post after GitHub finishes. No laptop or scheduled GitHub runner is needed. A scheduled job is not proof of publication.
