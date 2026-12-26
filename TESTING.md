# Verification report • local preview 0.3

Windows laptop with NVIDIA GeForce RTX 3050 6 GB, driver 581.80, Python 3.12.16. Setup.bat --auto passed in the configured environment. uv pip check reported 73 compatible packages including the two optional NVIDIA packages. Desktop source suite completed with **18 passed in 25.98 seconds**. Run Diagnose.bat to repeat. No private stream was used.

## Implemented and tested

- Run `node test_journal.cjs` to check journal watch-time and follower-rate aggregation and its empty state.
- FastAPI landing page and status, cross-site request guard basics, invalid import, invalid media, disk reserve, URL parsing, simulated interruption and cached download reuse. Download transport was mocked.
- Playwright with headless Microsoft Edge launched the local app, imported a synthetic video by path, added a manual cut and caption, then generated a timeline and metadata.
- Synthetic 24-second clip with a planted audio peak produced one non-overlapping cut around second 12. A five-second 30 fps vertical export was 1080×1920. One early NVENC run took 6.625 seconds for analysis and exports with speech disabled. No duration extrapolation.
- FFprobe verified H.264, AAC, frame rates, sizes, durations and audio/video duration difference under 100 ms on generated clips. FFmpeg decoded outputs with error checks. This does not measure perceptual lip sync.
- Download selection defaults to the highest available resolution up to 2160p and sorts by resolution and frame rate. Landscape exports preserve source dimensions; all accepted cuts receive a 540×960 vertical preview, while the Shorts limit controls full-size 1080×1920 outputs.
- Five layouts at 60 fps on synthetic 1280×960 footage. Timeline with two cuts, opening preview, one Short and a separate Funny compilation. Proxy creation, CPU fallback and NVIDIA encoding. FFmpeg 9.1 failed the NVIDIA API check. Bundled FFmpeg 7.1 passed.
- Synthetic OCR label, repeated feed deduplication, possible player matching, no-face negative test, multilingual SRT offsets, ASS burn-in and ITRANS mixed-script conversion. Native-speaker visual and timing acceptance is outstanding.
- Manual integration check using Windows synthetic English speech in a 24-second clip with full conversation and auto export produced 17 timed words and a 20-second 1080×1920 30 fps clip with audio. The separate English pass returned the original English sentence.
- One 17-word synthesized English reference produced zero normalized word errors on Tiny CPU and CUDA. One measurement including model initialization took 1.94 s CPU and 7.75 s CUDA. This very short sample cannot rank models or establish gaming accuracy.
- Three-hour synthetic 160×90 1 fps source probed at 10,800 seconds. Seeking to second 10,790 and exporting ten seconds succeeded. Selection was also unit tested at three hours. No sustained high-resolution benchmark.

## Implemented with limited or no validation

YouTube transport and live chat, multiple OBS tracks, real webcam and HUD detection, variable frame rate footage, large-v3 and Turbo inference, multilingual translation quality, optional local Ollama, AMD AMF, crash recovery and a fresh Windows install require separate tests. See TASKS.md for unsupported and pending work.

## Reproducible ASR comparison

From the activated environment run the following on an annotated CSV with file,start,end,language,reference columns. Use one row per reviewed segment, source seconds and UTF-8. Quote fields containing commas. Choose an output folder outside synced storage.

    python evaluate.py samples.csv --models tiny turbo large-v3 --output results.json

The evaluator reports normalized word and character edit rates and elapsed time including loading. These are per-sample results, not production throughput. Indian specialist models remain outside this evaluator.
