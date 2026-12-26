import os, json, re, math, wave, gc
import numpy as np
from media import run
from pathlib import Path
import sys

_dll_paths = []
for lib in (Path(sys.prefix) / "Lib/site-packages/nvidia").glob("*/bin"):
    os.environ["PATH"] = str(lib) + os.pathsep + os.environ["PATH"]
    _dll_paths.append(os.add_dll_directory(str(lib)))


def transcribe(path, d, o, status, ranges):
    from faster_whisper import WhisperModel
    import ctranslate2

    status("Loading Whisper " + o["model"] + " · first use downloads weights")
    cuda = False
    if o["profile"] not in ["CPU only", "Background", "Low VRAM"]:
        try:
            free = int(
                run(
                    "nvidia-smi",
                    "--query-gpu=memory.free",
                    "--format=csv,noheader,nounits",
                ).splitlines()[0]
            )
            cuda = (
                free > (4500 if o["model"].startswith("large") else 2900)
                and ctranslate2.get_cuda_device_count() > 0
            )
            if cuda:
                import ctypes

                for name in ["cublas64_12.dll", "cudnn64_9.dll"]:
                    ctypes.WinDLL(name)
        except Exception:
            cuda = False
    translations = []
    words = []
    corrections = dict(
        pair.split("=", 1)
        for pair in o.get("dictionary", "").split(",")
        if "=" in pair and pair.split("=")[0]
    )
    for device in ["cuda", "cpu"] if cuda else ["cpu"]:
        model = None
        try:
            model = WhisperModel(
                o["model"],
                device=device,
                compute_type="int8_float16" if device == "cuda" else "int8",
                cpu_threads=2 if o["profile"] == "Background" else 6,
            )
            translations = []
            words = []
            with wave.open(str(path)) as wav:
                for a, b in ranges:
                    while a < b:
                        status(f"Speech · {device} · {a:.1f}/{b:.1f} s")
                        if int(a * 16000) >= wav.getnframes():
                            break
                        wav.setpos(int(a * 16000))
                        audio = (
                            np.frombuffer(
                                wav.readframes(int(min(300, b - a) * 16000)),
                                dtype="<i2",
                            ).astype(np.float32)
                            / 32768
                        )
                        if len(audio) < 1600:
                            break
                        segments, _ = model.transcribe(
                            audio,
                            vad_filter=True,
                            multilingual=True,
                            word_timestamps=True,
                            hotwords=o.get("prompt"),
                            condition_on_previous_text=False,
                            beam_size=5 if o["profile"] == "Maximum accuracy" else 2,
                            hallucination_silence_threshold=2,
                        )
                        for seg in segments:
                            for w in seg.words or []:
                                text = w.word.strip()
                                words.append(
                                    dict(
                                        start=float(round(a + w.start, 3)),
                                        end=float(round(a + w.end, 3)),
                                        text=corrections.get(text, text),
                                        p=float(round(w.probability, 3)),
                                    )
                                )
                        if o.get("translate") and o["model"] != "turbo":
                            translated, _ = model.transcribe(
                                audio,
                                task="translate",
                                vad_filter=True,
                                condition_on_previous_text=False,
                            )
                            translations.extend(
                                (a + s.start, a + s.end, s.text.strip())
                                for s in translated
                            )
                        a += 300
            break
        except Exception:
            if device == "cpu":
                raise
            status("CUDA unavailable · retrying on CPU")
        finally:
            del model
            gc.collect()
    (d / "Transcripts/words.json").write_text(
        json.dumps(words, ensure_ascii=False), encoding="utf8"
    )
    if translations:
        (d / "Transcripts/English.srt").write_text(
            "".join(
                f"{i + 1}\n{stamp(a, 'srt')} --> {stamp(b, 'srt')}\n{s}\n\n"
                for i, (a, b, s) in enumerate(sorted(translations))
            ),
            encoding="utf8",
        )
    return words


def display(text, o):
    mode = o.get("script", "Original")
    if mode != "Original":
        from indic_transliteration import sanscript as s

        for prefix, source, lang in [
            ("[\u0c00-\u0c7f]+", s.TELUGU, "Telugu"),
            ("[\u0900-\u097f]+", s.DEVANAGARI, "Hindi"),
        ]:
            if mode in ["Roman mixed", "Roman " + lang]:
                text = re.sub(
                    prefix, lambda m: s.transliterate(m.group(), source, s.ITRANS), text
                )
    for term in o.get("muteWords", "").split(","):
        if term.strip():
            text = re.sub(re.escape(term.strip()), "****", text, flags=re.I)
    if o.get("case") == "Upper":
        text = text.upper()
    if o.get("case") == "Lower":
        text = text.lower()
    return text


def color(o):
    value = o.get("color", "#FFFF00").strip("#")
    return (
        value[4:6] + value[2:4] + value[:2]
        if re.fullmatch("[0-9a-fA-F]{6}", value)
        else "00FFFF"
    )


def stamp(t, mode):
    n = round(t * (100 if mode == "ass" else 1000))
    secs, frac = divmod(n, 100 if mode == "ass" else 1000)
    h, r = divmod(secs, 3600)
    base = f"{h:02}:{r // 60:02}:{r % 60:02}"
    return base + (
        f".{frac:02}"
        if mode == "ass"
        else ("," if mode == "srt" else ".") + f"{frac:03}"
    )


def subtitles(d, tag, c, o, vertical):
    path = d / "Subtitles" / (tag + ("_vertical" if vertical else ""))
    w, h = (1080, 1920) if vertical else (1920, 1080)
    font = re.sub(r"[,\r\n]", "", o["font"])
    ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,{font},{int(o["size"])},&H00FFFFFF,&H0000FFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,4,1,2,55,55,{int(h * min(0.8, max(0.02, o.get("margin", 20) / 100)))},1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    plain = {"srt": "", "vtt": "WEBVTT\n\n"}
    words = sorted(
        [
            (
                max(0, x["start"] - c["start"]),
                min(x["end"], c["end"]) - c["start"],
                re.sub(r"[{}\\\r\n]", "", display(x["text"], o)),
            )
            for x in c["words"]
            if min(c["end"], x["end"]) > max(c["start"], x["start"])
        ]
    )
    for i in range(0, len(words), 3):
        group = words[i : i + 3]
        for mode in plain:
            line = " ".join(t for _, _, t in group)
            plain[mode] += (
                f"{i // 3 + 1}\n{stamp(group[0][0], mode)} --> {stamp(group[-1][1], mode)}\n{line}\n\n"
            )
        for k, (a, b, _) in enumerate(group):
            line = " ".join(
                (r"{\c&H" + color(o) + "&}" + t + r"{\rMain}") if k == j else t
                for j, (_, _, t) in enumerate(group)
            )
            ass += (
                f"Dialogue: 0,{stamp(a, 'ass')},{stamp(b, 'ass')},Main,,0,0,0,,{line}\n"
            )
    for ext, text in {**plain, "ass": ass}.items():
        path.with_suffix("." + ext).write_text(text, encoding="utf8")
    return path.with_suffix(".ass")
