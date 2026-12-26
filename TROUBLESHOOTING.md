# Troubleshooting

- If the browser cannot connect, check the console, wait for the encoder probe and visit http://127.0.0.1:8731. Run a single instance. Reopen the terminal after installing WinGet tools if PATH has not refreshed.
- For YouTube errors, check rights, URL and availability. Try without chat. For restricted or unavailable streams use your own OBS recording or a copy obtained from YouTube Studio. No DRM bypass is provided.
- For slow analysis, disable OCR and Full conversation, choose Tiny or off, and check free space. Video proxy creation and a long speech pass may take substantial time. Pause waits for the next checkpoint. Retry can repeat a stage and reuse an existing proxy. If you changed the source file, create a new project.
- No cuts means the peak threshold was not met. Add a cut at the player position or use Full conversation. Check the analysis track. Music and quiet speech can confound peak detection.
- No captions can mean silent footage, no detected speech, a missing model, or timestamps outside the trim. Add words manually. Check Windows fonts for boxes or broken scripts.
- For failed jobs, inspect Logs/error.txt. Fix the source or settings and retry. Close any player locking existing output files. Verify that a download completed before removing an original.
- Disk use grows with imports and renders. Close the app and back up any files you want before manually clearing unused caches. Removing referenced files prevents re-export. Keep queue.db for library history.
- CPU speech and CPU H.264 encoding are independent fallbacks. Test CPU only if GPU processing fails. No driver installation or security exclusion is needed.
