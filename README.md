# ZANY AI CLIPPER • local preview 0.3

A Windows editing studio for Khaja / ZANYISLIVE. Double-click Start.bat and keep its console open. Visit http://127.0.0.1:8731 in Edge if needed. Close the server with Ctrl+C after work finishes.

## Three project workflows

Choose a workflow in **Add source** before importing. Open a ready project to switch between tools without downloading the recording again.

- **Clipping** edits individual cuts, captions and groups. Export clips creates landscape highlights and vertical Shorts/Reels up to the configured Shorts count. The combined option also creates a chronological video.
- **Long-form Video** lets you include or exclude segments and move them into playback order. New segments start with their Clipping acceptance setting until you override it. Set a maximum duration, optionally preview the first segment, and save or export the timeline. The result is in `Long_Videos/ZANYISLIVE.mp4`. The combined export also writes this path, so copy any version you want to keep before exporting again.
- **Gameplay Review** skips automatic exports on import. Step by the estimated frame interval, slow down playback, and log CS2 decisions or mistakes. **Clip this moment** opens Clipping with up to five seconds of lead-in. Notes stay in the browser. Frame steps use the average frame rate and can be approximate with variable-rate recordings.

## Source quality

YouTube imports check the formats available to yt-dlp on each run. The highest resolution wins, then frame rate and video bitrate. Older download height settings are ignored. A replay may initially have only lower resolutions while YouTube processes it. Check the source dimensions above the player and re-import later if necessary. The downloader reuses files for the same format combination.

The editor requests the original video. If the browser cannot decode it, a warning identifies the 15 fps analysis preview. All renders read the original file. Restart the app after updating and re-import older projects to review a newly available higher resolution.

| Stream | Highlights and compilations | Shorts and Reels |
|---|---|---|
| 1080p | 1920 × 1080 | 1080 × 1920 |
| 1440p | 2560 × 1440 | 1440 × 2560 |
| 2160p | 3840 × 2160 | 2160 × 3840 |

Frame timing follows the source. Vertical framing crops or scales the picture to fit the layout. High-quality H.264 and AAC encoding is lossy. Keep the original for future edits. Higher resolutions need more disk space and rendering time.

## Downloads and project removal

Use **Add source** to queue a YouTube replay or local recording. **Downloads** shows the active job and numbered waiting list. Local file transfers finish before processing enters the queue.

- **Pause** holds a waiting job immediately. Running downloads and processing stop at the next checkpoint so the next project can start.
- **Resume** puts a paused project at the end. Downloads can reuse partial files. Some analysis or rendering steps may restart.
- **Unqueue** keeps the project in your library. Choose **Add to queue** on its row to run it again.
- **Remove project** permanently removes the library record, including project settings and cut edits, after confirmation. Pause a running job first. Original recordings, cached downloads, project folders, exported clips and browser journal entries remain on disk. Removing a project does not reclaim disk space.

## First cut

1. Use the Home, Upload & Download, and Settings pages to navigate the studio. Settings apply to new projects. Tiny is a quick speech baseline; select off for editing without speech.
2. Paste an absolute local file path to avoid an extra copy. Alternatively paste an authorized YouTube replay URL. Downloads default to the best available quality and prefer higher frame rates when available. Choosing or dropping files copies them locally and queues processing with current settings. One job runs at a time.
3. Auto Mode exports automatically. Turn it off before import for review first. Open a library item on Home, click a score to seek, edit boundaries in source seconds, reject unwanted cuts, or use Cut here. With focus outside the controls, Space toggles playback, arrows seek, I and O mark boundaries.
4. Add or edit words at absolute source timestamps. Orange indicates confidence below 0.6. Save edits explicitly before leaving. Export accepted cuts to render changes. Pick a compilation category to create an additional group video. Verify classifications. Reels use the same encoded vertical video as Shorts.
5. Open project folder for outputs. Landscape highlights retain the source resolution; selected Shorts/Reels use the source short edge, and other cuts get a lightweight 540×960 vertical preview. The long video uses chronological cuts with an optional short best-moment preview. Requested minutes cap the timeline. The default selection can use more candidates for the timeline than for Shorts. No footage is padded. Exports are re-encoded and may not be bit-for-bit identical to the source. Re-export can overwrite matching filenames and leave older, differently named renders. Check the current cuts before publishing.

## Calibration and ranking

After import, expand HUD calibration. Drag from corner to corner around the feed and webcam separately. Enter your player aliases separated by commas. Enable OCR in analysis and use Reanalyze. This replaces cut edits. Leave OCR off for the fastest import. The calibration frame comes from the first 30 seconds. The automatic webcam option looks for repeated faces near the edges and falls back to Blur if no face is found. Center and face layouts can crop the HUD. Full HUD and Blur retain the whole frame.

Weights are gameplay, audio spike, trigger phrase, motion, chat and speech density. Missing inputs are excluded from the initial weighted average. Candidate-only speech adds a trigger bonus after selection. Full conversation transcribes the entire track and reranks. Scores are relative editing heuristics, not probabilities. An OCR confidence describes recognized text. It does not establish that a kill happened. The HUD JSON records possible alias sequences. Menus, music, gunfire and overlays can cause false positives.

## Speech and privacy

The analysis track number starts at zero. Exports use the first audio track. Choose a mixed track as the first source track if commentary is separate. Type corrections as exact pairs such as Zani=ZANY,Khajaa=Khaja. The editable dictionary, trigger list and layout preferences persist in this browser. Reanalyze to apply speech settings.

Word timestamps drive ASS highlighting. SRT and VTT group up to three words. Roman output uses ITRANS spelling for Telugu and Devanagari spans and can look formal. Caption masking does not mute audio. English translation writes a separate source-time Transcripts/English.srt for analyzed ranges, excluding Turbo. Review translations, names and timing manually. Use Nirmala UI for Indic scripts.

Projects default to %LOCALAPPDATA%\ZanyAIClipper\Projects. Set ZANY_HOME to a local folder before launch to change this. SQLite tracks the library. Imports and Downloads are shared caches. Original/source.txt references your recording. Keep the source available. The desktop folder may sync via OneDrive. Projects and models use separate local paths by default. No automatic publishing. Allow network access for installation, model weights and authorized imports. Optional Ollama sends transcript excerpts to the local service on port 11434. Enable it only with trusted local models and local-only service configuration. Generated text always requires review.

See TESTING.md and TASKS.md for scope and limitations.

## ZANYISLIVE • two-week CS2 experiment

After processing, open a Ready job. The two panels below the player share a browser-local journal. Use the same browser profile and local address. Download the JSON before clearing browser data or deleting footage. The download contains notes and metrics only. There is no automatic import, match analysis or social account sync.

### After each FACEIT match

1. Review two lost fights and one won fight, including quiet rounds outside the suggested cuts. Pause before first contact. Say what the radar, audio, team calls, clock and economy told you. Separate information available then from what the replay reveals.
2. In **CS2 review**, mark the decision time and write map, side, round, evidence and one alternative. For example, “Mirage CT R8, missed window AWP shot. No flash or trade available. Drop to jungle after the shot.” Use the replay button for five seconds of lead-in. A single POV cannot establish teammate vision or exact movement speed.
3. Use the most repeated category in the last 20 notes as a practice idea. Counts reflect what you chose to log. Check progress separately with opportunities as the denominator. For example, record unsupported re-peeks out of ten missed AWP shots before and after practice. If the next ten have fewer, keep the routine and check another set.
4. For a Deagle duel, check aim height and movement separately. If available, compare your observations with the definitions for crosshair placement, counter-strafing and trades in the [Leetify glossary](https://leetify.com/blog/leetify-stats-glossary/). Treat its historic thresholds as tool definitions.

### Turn one decision into a post

Try three posts each week on your main platform. Use six distinct rounds of similar length. Alternate Decision and Lesson openings, three of each. Keep language, edit pace and posting window similar. Save Reaction for the next experiment.

- Decision opening — “I missed the AWP shot. Would you peek again?” Show the threat, let the choice play out, then show the consequence.
- Lesson opening — “I gave him the same angle twice.” Replay just the second peek and point out the available cover.
- Reaction opening — Keep your natural Telugu or Hindi call, then subtitle the meaning in English. Check names, slang and weapon captions manually.

Seek to the setup, use **Cut here**, adjust the end and inspect the vertical preview. Keep the crosshair, opponent and relevant HUD visible. Check that an opening preview does not spoil the answer. Remove private voice chat and personal details before posting.

### At 48 hours

Select the matching clip and enter one result per platform in **Clip growth**. Leave unavailable follower data blank. Remove and re-enter corrections. The panel averages post watch times equally and divides total attributed follows by total views for posts with follower data. It includes all projects and dates. Use the JSON for a specific date range.

Look for openings that improve both viewing and follows per 1,000 views. If only one improves, inspect the individual posts and repeat the test. Six posts are a pilot. The 48-hour window and cadence are experiment choices.

- [YouTube Shorts analytics](https://support.google.com/youtube/answer/9314355?hl=en-gb) distinguishes staying versus swiping from duration among viewers who stayed. If people swipe early, test a clearer first frame.
- [Instagram Reels insights](https://about.fb.com/news/2023/04/instagram-reels-trending-audio-and-gifts-updates/) explains average watch time. If viewers leave before the duel, try shortening the setup.
- [TikTok recommendation overview](https://newsroom.tiktok.com/how-we-recommend-videos?lang=en-IE) describes completion as an interest signal. Check whether the replay earns its extra seconds. This overview does not establish current ranking weights.
