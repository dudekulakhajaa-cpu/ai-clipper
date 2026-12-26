# Windows installation

On this configured machine run Start.bat. On a fresh Windows 11 x64 system extract the project, run Setup.bat and choose a speech model. Keep a few GB free for tools plus storage for recordings, proxies, models and multiple exports. Tiny is the default. Setup.bat --auto selects Tiny. Change the analysis model in the browser separately. The first use of a new model downloads weights.

Setup uses WinGet for uv and Gyan FFmpeg where missing, uv for managed Python 3.12 and pinned wheels, and bundled Node with npm ci to rebuild React. WinGet verifies installer hashes and npm uses the package lock. Requirements are version pins, not a fully hash-locked supply chain. npm dependencies are only needed for development and rebuilding. The prebuilt bundle is included.

The virtual environment lives at %LOCALAPPDATA%\ZanyAIClipper\env. Shortcut.bat optionally creates a desktop link. Update.bat rebuilds the current source and refreshes pinned packages after you install a new release. It does not fetch arbitrary application updates. Diagnose.bat runs hardware probes and tests. The browser test needs Microsoft Edge.

Developer commands from the project folder in cmd.exe

    call "%LOCALAPPDATA%\ZanyAIClipper\env\Scripts\activate.bat"
    python -m pytest -q
    python app.py --quiet

The standard FFprobe reads stream metadata. The app tries a real encode before selecting an encoder. The pinned imageio-ffmpeg binary handles NVIDIA encoding to support the laptop driver. Other FFmpeg operations use the system build. CUDA speech needs compatible cuBLAS 12 and cuDNN 9 libraries. CPU int8 remains available.

Reference documentation

- [uv managed Python](https://docs.astral.sh/uv/guides/install-python/)
- [Faster-Whisper requirements](https://github.com/SYSTRAN/faster-whisper#gpu)
- [Whisper model and translation notes](https://github.com/openai/whisper#available-models-and-languages)
- [yt-dlp JavaScript runtimes](https://github.com/yt-dlp/yt-dlp/wiki/EJS)
InstallCUDA.bat adds the optional pinned NVIDIA libraries after Setup. They are already installed on the tested laptop.
