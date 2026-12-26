# ZANY AI CLIPPER • local preview 0.3

A Windows editing studio for Khaja / ZANYISLIVE. Double-click Start.bat and keep its console open. Visit http://127.0.0.1:8731 in Edge if needed. Close the server with Ctrl+C after work finishes.

## First cut

1. Use the Home, Upload & Download, and Settings pages to navigate the studio. Settings apply to new projects. Tiny is a quick speech baseline; select off for editing without speech.
2. Paste an absolute local file path to avoid an extra copy. Alternatively paste an authorized YouTube replay URL. Downloads default to the best available quality up to 4K and prefer higher frame rates when available. Choosing or dropping files copies them locally and queues processing with current settings. One job runs at a time.
3. Auto Mode exports automatically. Turn it off before import for review first. Open a library item on Home, click a score to seek, edit boundaries in source seconds, reject unwanted cuts, or use Cut here. With focus outside the controls, Space toggles playback, arrows seek, I and O mark boundaries.
4. Add or edit words at absolute source timestamps. Orange indicates confidence below 0.6. Save edits explicitly before leaving. Export accepted cuts to render changes. Pick a compilation category to create an additional group video. Verify classifications. Reels use the same encoded vertical video as Shorts.
5. Open project folder for outputs. Landscape highlights retain the source resolution; selected Shorts/Reels render at 1080×1920, and every cut gets a lightweight 540×960 vertical preview. The long video uses chronological cuts with an optional short best-moment preview. Requested minutes cap the timeline. The default selection can use more candidates for the timeline than for Shorts. No footage is padded. Exports are re-encoded and may not be bit-for-bit identical to the source. Re-export can overwrite matching filenames and leave older, differently named renders. Check the current cuts before publishing.

## Calibration and ranking

After import, expand HUD calibration. Drag from corner to corner around the feed and webcam separately. Enter your player aliases separated by commas. Enable OCR in analysis and use Reanalyze. This replaces cut edits. Leave OCR off for the fastest import. The calibration frame comes from the first 30 seconds. The automatic webcam option looks for repeated faces near the edges and falls back to Blur if no face is found. Center and face layouts can crop the HUD. Full HUD and Blur retain the whole frame.

Weights are gameplay, audio spike, trigger phrase, motion, chat and speech density. Missing inputs are excluded from the initial weighted average. Candidate-only speech adds a trigger bonus after selection. Full conversation transcribes the entire track and reranks. Scores are relative editing heuristics, not probabilities. An OCR confidence describes recognized text. It does not establish that a kill happened. The HUD JSON records possible alias sequences. Menus, music, gunfire and overlays can cause false positives.

## Speech and privacy

The analysis track number starts at zero. Exports use the first audio track. Choose a mixed track as the first source track if commentary is separate. Type corrections as exact pairs such as Zani=ZANY,Khajaa=Khaja. The editable dictionary, trigger list and layout preferences persist in this browser. Reanalyze to apply speech settings.

Word timestamps drive ASS highlighting. SRT and VTT group up to three words. Roman output uses ITRANS spelling for Telugu and Devanagari spans and can look formal. Caption masking does not mute audio. English translation writes a separate source-time Transcripts/English.srt for analyzed ranges, excluding Turbo. Review translations, names and timing manually. Use Nirmala UI for Indic scripts.

Projects default to %LOCALAPPDATA%\ZanyAIClipper\Projects. Set ZANY_HOME to a local folder before launch to change this. SQLite tracks the library. Imports and Downloads are shared caches. Original/source.txt references your recording. Keep the source available. The desktop folder may sync via OneDrive. Projects and models use separate local paths by default. No automatic publishing. Allow network access for installation, model weights and authorized imports. Optional Ollama sends transcript excerpts to the local service on port 11434. Enable it only with trusted local models and local-only service configuration. Generated text always requires review.

See TESTING.md and TASKS.md for scope and limitations.
