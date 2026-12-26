from media import *
import numpy as np, cv2, math, time
from rapidfuzz import fuzz


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")


def select(rows, duration, o):
    length = max(1, min(180, float(o["length"]), duration))
    picked = []
    target = (
        max(o["limit"], math.ceil(o.get("minutes", 0) * 60 / length))
        if o["limit"]
        else 0
    )
    for score, t, reason in sorted(rows, reverse=True):
        a = round(max(0, min(duration - length, t - length * 0.57)), 3)
        b = round(min(duration, a + length), 3)
        if any(a < x["end"] and b > x["start"] for x in picked):
            continue
        picked.append(
            dict(
                start=a,
                end=b,
                peak=t,
                score=min(100, round(score)),
                reason=reason,
                keep=True,
                words=[],
            )
        )
        if target and len(picked) >= target:
            break
    return picked


def analyze(src, d, m, o, status, codec):
    start = time.monotonic()
    n = math.ceil(m["duration"])
    space(n * 280000)
    proxy = d / "Proxies/review.mp4"
    audio = d / "Audio/mic.wav"
    cpu = o["profile"] in ["CPU only", "Background"]
    if not proxy.exists() or not (d / "Analysis/proxy.ok").exists():
        status("Building review proxy")
        encode(
            [
                "-i",
                src,
                "-map",
                "0:v:0",
                "-map",
                "0:a:0?",
                "-vf",
                "fps=15,scale=854:-2",
            ],
            proxy,
            "libx264" if cpu else codec,
            proxy=True,
            progress=(status, m["duration"]),
        )
        (d / "Analysis/proxy.ok").touch()
    ff("-ss", min(n // 2, 30), "-i", proxy, "-frames:v", 1, d / "Analysis/frame.jpg")
    signals = np.zeros((n, 6))
    available = np.array([o["ocr"], bool(m["audio"]), False, True, False, False])
    if o.get("autoFace"):
        from camera import detect

        box = detect(proxy, n)
        if box:
            o["face"] = box
            save_json(d / "Analysis/face.json", box)
        elif o["layout"] in ["Face top", "Floating"]:
            o["layout"] = "Blur"
    chat = src.with_suffix(".live_chat.json")
    if chat.exists():
        with chat.open(encoding="utf8") as f:
            for line in f:
                try:
                    sec = (
                        int(
                            json.loads(line)["replayChatItemAction"][
                                "videoOffsetTimeMsec"
                            ]
                        )
                        // 1000
                    )
                    if 0 <= sec < n:
                        signals[sec, 4] += 1
                except (ValueError, KeyError, TypeError):
                    continue
        counts = np.convolve(signals[:, 4], np.ones(min(7, n)), mode="same")
        if counts.max() >= 5:
            signals[:, 4] = np.clip(
                (counts - counts.mean()) / max(5, counts.std() * 4), 0, 1
            )
            available[4] = True
        else:
            signals[:, 4] = 0
    if m["audio"]:
        status("Measuring audio changes")
        ff(
            "-i",
            src,
            "-map",
            f"0:a:{int(o['track'])}",
            "-ac",
            1,
            "-ar",
            16000,
            "-af",
            "highpass=f=85",
            "-c:a",
            "pcm_s16le",
            audio,
        )
        import wave

        levels = []
        with wave.open(str(audio)) as w:
            for i in range(n):
                x = np.frombuffer(w.readframes(16000), dtype="<i2").astype(float)
                levels.append(10 * np.log10(1 + np.mean(x * x)) if x.size else 0)
        baseline = np.median(
            np.lib.stride_tricks.sliding_window_view(
                np.pad(levels, 8, mode="edge"), 17
            ),
            axis=1,
        )
        signals[:, 1] = np.clip((levels - baseline - 3) / 15, 0, 1)
    cap = cv2.VideoCapture(str(proxy))
    prev = None
    stride = {"Fast": 2, "Background": 2}.get(o["profile"], 1)
    started = time.monotonic()
    for i in range(n):
        for _ in range(14):
            cap.grab()
        ok, img = cap.read()
        if not ok:
            break
        gray = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (128, 72))
        if prev is not None:
            signals[i, 3] = cv2.absdiff(gray, prev).mean()
        prev = gray
        if i % 100 == 0:
            status(
                f"Motion scan {i}/{n}s · scan ETA {round((time.monotonic() - started) * (n - i) / i)}s"
                if i
                else "Motion scan"
            )
    cap.release()
    motion = signals[:, 3]
    motion[:] = np.clip((motion - np.median(motion) - 5) / 35, 0, 1)
    if o["ocr"]:
        from feed import scan

        scan(src, d, o, status, signals, stride)
    words = []
    speech = m["audio"] and o["model"] != "off"

    def rank():
        weights = (
            np.maximum(0, np.array(list(map(float, o["weights"].split(",")))))
            * available
        )
        scores = signals @ weights * 100 / max(weights.sum(), 0.001)
        reasons = [
            "HUD candidate",
            "audio spike",
            "reaction phrase",
            "motion",
            "chat",
            "commentary",
        ]
        return select(
            [
                (
                    float(scores[i]),
                    int(i),
                    " + ".join(r for r, x in zip(reasons, signals[i]) if x > 0.2),
                )
                for i in np.where(signals.max(axis=1) >= 0.45)[0]
            ],
            m["duration"],
            o,
        )

    clips = rank()
    if speech and (clips or o["full"]):
        from speech import transcribe

        words = transcribe(
            audio,
            d,
            o,
            status,
            [(0, m["duration"])]
            if o["full"]
            else [(c["start"], c["end"]) for c in clips],
        )
        if words:
            available[[2, 5]] = True
            triggers = [
                t.strip().lower() for t in o["triggers"].split(",") if t.strip()
            ]
            for k, w in enumerate(words):
                t = min(n - 1, int(w["start"]))
                signals[t, 5] = min(1, signals[t, 5] + 0.1)
                phrase = " ".join(
                    x["text"].lower().strip(".,!?") for x in words[k : k + 4]
                )
                if any(
                    fuzz.ratio(phrase.split(" ")[0], a) >= 85
                    or phrase.startswith(a + " ")
                    or phrase == a
                    for a in triggers
                ):
                    signals[t, 2] = 1
            if o["full"]:
                clips = rank()
            for c in clips:
                c["words"] = [w for w in words if c["start"] <= w["start"] < c["end"]]
                if (
                    not o["full"]
                    and signals[int(c["start"]) : math.ceil(c["end"]), 2].any()
                ):
                    c["score"] = min(100, c["score"] + 15)
                    c["reason"] += " + reaction phrase"
            for c in clips:
                if re.search(
                    r"\b(haha+|lol|lmao|funny|hilarious)\b",
                    " ".join(w["text"] for w in c["words"]),
                    re.I,
                ):
                    c["group"] = "Funny"
            clips.sort(key=lambda c: -c["score"])
    save_json(
        d / "Analysis/signals.json",
        dict(seconds=time.monotonic() - start, signals=signals.tolist(), clips=clips),
    )
    return clips


def layout(o, short_edge=1080):
    w = max(2, round(short_edge / 2) * 2)
    h = round(w * 8 / 9) * 2
    size = f"{w}:{h}"
    fit = f"scale={size}:flags=lanczos:force_original_aspect_ratio=decrease:force_divisible_by=2"
    def fill(width, height):
        box = f"{width}:{height}"
        return f"scale={box}:flags=lanczos:force_original_aspect_ratio=increase,crop={box},setsar=1"

    full = fill(w, h)
    if o["layout"] == "Center":
        return full
    if o["layout"] == "Full HUD":
        return fit + f",pad={size}:(ow-iw)/2:(oh-ih)/2"
    if o["layout"] == "Blur":
        return f"split[a][b];[a]{full},boxblur=24:2[bg];[b]{fit}[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2"
    x, y, fw, fh = map(float, o["face"])
    cam = f"split[a][b];[a]crop=iw*{fw}:ih*{fh}:iw*{x}:ih*{y},"
    def scaled(value):
        return round(value * w / 2160) * 2

    if o["layout"] == "Floating":
        return cam + f"scale={scaled(410)}:-2:flags=lanczos[cam];[b]{full}[g];[g][cam]overlay={scaled(40)}:{scaled(110)}"
    top = scaled(580)
    return cam + f"{fill(w, top)}[cam];[b]{fill(w, h-top)}[g];[cam][g]vstack"


def export(src, d, m, o, status, clips, codec, target="all"):
    if o["profile"] in ["CPU only", "Background"]:
        codec = "libx264"
    long_only = target == "long"
    cuts = [c for c in clips if c.get("episode", c["keep"])] if long_only else [
        c for c in clips if c["keep"]
    ]
    if long_only:
        cuts.sort(key=lambda c: (c.get("position", float("inf")), c["start"]))
        (d / "Long_Videos" / "Segments").mkdir(exist_ok=True)
    if not cuts:
        raise ValueError("Accept at least one cut")
    if not long_only:
        for c in clips:
            c.pop("preview", None)
    for c in cuts:
        if not 0 <= c["start"] < c["end"] <= m["duration"] + 0.001:
            raise ValueError("Invalid cut times")
    space(sum(c["end"] - c["start"] for c in cuts) * 9000000)
    parts = []
    shorts = cuts[: int(o["limit"]) or None]
    ordered = cuts if long_only else sorted(cuts, key=lambda a: a["start"])
    for i, c in enumerate(ordered):
        a, b = c["start"], c["end"]
        tag = (
            f"{i + 1:03}_{int(a) // 3600:02}-{int(a) // 60 % 60:02}-{int(a) % 60:02}_"
            + re.sub("[^a-zA-Z]+", "_", c["reason"])[:38]
        )
        c["tag"] = tag
        status(f"Rendering {i + 1}/{len(cuts)} · {tag}")
        ff(
            "-ss",
            min(b - 0.05, max(a, c.get("peak", (a + b) / 2))),
            "-i",
            src,
            "-frames:v",
            1,
            d / f"Thumbnails/{tag}.jpg",
        )
        source_args = [
            "-ss",
            a,
            "-i",
            src,
            "-map",
            "0:v:0",
            "-map",
            "0:a:0?",
            "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ar",
            48000,
            "-fps_mode", "passthrough",
        ]
        for vertical in [False, True]:
            if vertical and long_only:
                continue
            is_short = c in shorts
            if not vertical:
                folder = "Long_Videos/Segments" if long_only else "Highlights"
                vf = "pad=ceil(iw/2)*2:ceil(ih/2)*2"
            elif is_short:
                folder = "Shorts"
                vf = layout(o, min(m["width"], m["height"]))
            else:
                folder = "Previews"
                vf = layout(o, 540)
            if c["words"]:
                from speech import subtitles

                ass = subtitles(d, tag, c, o, vertical)
                if o["burn"]:
                    vf += ",ass=filename='" + ass.as_posix().replace(":", "\\:") + "'"
            out = d / f"{folder}/{tag}.mp4"
            render_args = [*source_args, "-vf", vf + ",setsar=1"]
            encode([*render_args, "-t", b - a], out, codec, proxy=vertical and not is_short)
            if not vertical and c is cuts[0]:
                opening_args = render_args
            if vertical and is_short:
                c["preview"] = "Shorts/" + out.name
                shutil.copyfile(out, d / "Reels" / out.name)
            elif vertical:
                c["preview"] = "Previews/" + out.name
            else:
                parts.append(out)
    if target == "clips":
        return
    status("Assembling timeline")
    timeline = d / "Long_Videos"
    duration_limit = max(1, o["minutes"] * 60)
    manifest = timeline / "cuts.txt"
    intro = ""
    if len(parts) > 1 and o.get("hook", True):
        best = cuts[0]
        offset = max(
            0,
            min(
                best["end"] - best["start"] - 4,
                best.get("peak", best["start"]) - best["start"] - 2,
            ),
        )
        hook = timeline / "opening.mp4"
        # Seek after filtering so burned captions keep their clip-relative timestamps.
        duration = min(4, best["end"] - best["start"] - offset)
        encode([*opening_args, "-ss", offset, "-t", duration], hook, codec)
        intro = "file 'opening.mp4'\n"
        o["openingDuration"] = probe(hook)["duration"]
    else:
        o["openingDuration"] = 0
    prefix = "Segments" if long_only else "../Highlights"
    manifest.write_text(intro + "".join(f"file '{prefix}/{p.name}'\n" for p in parts))
    ff(
        "-f",
        "concat",
        "-safe",
        0,
        "-i",
        manifest,
        "-t",
        duration_limit,
        "-c",
        "copy",
        "-movflags",
        "+faststart",
        timeline / "ZANYISLIVE.mp4",
    )
    for group in [
        "Funny",
        "Kills",
        "Clutches",
        "Fails",
        "Team",
        "Rage",
        "Wholesome",
        "Comeback",
        "Skill",
    ]:
        chosen = [
            c for c in ordered if c.get("group") == group
        ]
        if chosen:
            playlist = timeline / (group + ".txt")
            playlist.write_text(
                "".join(f"file '{prefix}/" + c["tag"] + ".mp4'\n" for c in chosen)
            )
            ff(
                "-f",
                "concat",
                "-safe",
                0,
                "-i",
                playlist,
                "-c",
                "copy",
                timeline / (group + ".mp4"),
            )
    from publish import metadata

    metadata(d, ordered, o)
