import subprocess as sp, json, shutil, os, re
from pathlib import Path
from fractions import Fraction
from urllib.parse import urlparse, parse_qs
import psutil

ROOT = Path(
    os.getenv(
        "ZANY_HOME", Path(os.environ["LOCALAPPDATA"]) / "ZanyAIClipper" / "Projects"
    )
)
ROOT.mkdir(parents=True, exist_ok=True)


def run(*args):
    p = sp.run(list(map(str, args)), capture_output=True)
    if p.returncode:
        raise ValueError(p.stderr.decode(errors="replace")[-1600:])
    return p.stdout


def ff(*args, progress=None):
    import imageio_ffmpeg

    cmd = (
        imageio_ffmpeg.get_ffmpeg_exe() if "h264_nvenc" in args else "ffmpeg",
        "-nostdin",
        "-loglevel",
        "error",
        "-y",
        *args,
    )
    if not progress:
        return run(*cmd)
    import time, tempfile

    status, duration = progress
    started = time.monotonic()
    with tempfile.TemporaryFile() as errors:
        with sp.Popen(
            [cmd[0], "-progress", "pipe:1", "-stats_period", "2", *map(str, cmd[1:])],
            stdout=sp.PIPE,
            stderr=errors,
        ) as proc:
            try:
                for line in proc.stdout:
                    if not line.startswith(b"out_time_us="):
                        continue
                    val = line.strip().split(b"=")[1]
                    if not val.isdigit():
                        continue
                    seconds = int(val) / 1e6
                    if seconds > 0:
                        eta = max(
                            0,
                            (duration - seconds)
                            * (time.monotonic() - started)
                            / seconds,
                        )
                        status(
                            f"Review proxy {min(100, 100 * seconds / duration):.1f}% · ETA {eta:.0f}s"
                        )
            except BaseException:
                proc.terminate()
                raise
            if proc.wait():
                errors.seek(0)
                raise ValueError(errors.read().decode(errors="replace")[-1600:])


def probe(path):
    data = json.loads(
        run(
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            path,
        )
    )
    v = next(
        (
            s
            for s in data["streams"]
            if s["codec_type"] == "video" and not s["disposition"]["attached_pic"]
        ),
        None,
    )
    if not v:
        raise ValueError("No video stream")
    return dict(
        duration=float(data["format"]["duration"]),
        width=v["width"],
        height=v["height"],
        fps=float(Fraction(v["avg_frame_rate"] if v["avg_frame_rate"] != "0/0" else v["r_frame_rate"])),
        audio=sum(s["codec_type"] == "audio" for s in data["streams"]),
        codec=v["codec_name"],
    )


def space(need):
    if shutil.disk_usage(ROOT).free < need + 500_000_000:
        raise ValueError("Insufficient free disk space")


def video_id(url):
    u = urlparse(url)
    if u.scheme != "https" or u.hostname not in [
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "youtu.be",
    ]:
        raise ValueError("Use a YouTube HTTPS URL")
    key = parse_qs(u.query).get("v", [u.path.split("/")[-1]])[0]
    if not re.fullmatch("[a-zA-Z0-9_-]{11}", key):
        raise ValueError("Invalid YouTube ID")
    return key


QUALITY_ORDER = ["res", "fps", "vbr", "abr"]


def download(url, status, chat=False):
    from yt_dlp import YoutubeDL

    folder = ROOT / "Downloads" / video_id(url) / "best"
    folder.mkdir(parents=True, exist_ok=True)

    def progress(d):
        total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        got = d.get("downloaded_bytes", 0)
        space(max(0, total - got))
        status(
            f"Download {got / 1e6:.1f} / {total / 1e6:.1f} MB Â· {(d.get('speed') or 0) / 1e6:.1f} MB/s"
        )

    with YoutubeDL(
        dict(
            writesubtitles=chat,
            subtitleslangs=["live_chat"],
            format="bv*+ba/b",
            format_sort=QUALITY_ORDER,
            format_sort_force=True,
            skip_unavailable_fragments=False,
            outtmpl=str(folder / "%(format_id)s" / "stream.%(ext)s"),
            js_runtimes={"node": {}},
            continuedl=True,
            noplaylist=True,
            progress_hooks=[progress],
            quiet=True,
        )
    ) as y:
        info = y.extract_info("https://www.youtube.com/watch?v=" + video_id(url))
    selected = info["requested_downloads"][0]
    file = Path(selected["filepath"])
    title = (info.get("title") or "").strip()
    if title:
        (file.parent / "title.txt").write_text(title, encoding="utf8")
    actual = probe(file)
    if any(selected.get(k) and actual[k] != selected[k] for k in ("width", "height")):
        raise ValueError("Download resolution differs from the selected stream")
    if selected.get("fps") and actual["fps"] < selected["fps"] * 0.99:
        raise ValueError("Download frame rate is below the selected stream")
    return file


def encoder():
    for name in ["h264_nvenc", "h264_amf"]:
        try:
            ff(
                "-f",
                "lavfi",
                "-i",
                "color=s=1920x1080",
                "-frames:v",
                "3",
                "-c:v",
                name,
                "-f",
                "null",
                "-",
            )
            return name
        except ValueError:
            pass
    return "libx264"


def encode(args, out, codec, proxy=False, progress=None):
    for name in dict.fromkeys([codec, "libx264"]):
        try:
            if proxy:
                opts = ["-preset", "veryfast", "-crf", "19"] if name == "libx264" else ["-b:v", "1200k"]
            elif name == "libx264":
                opts = ["-preset", "medium", "-crf", "15"]
            elif name == "h264_nvenc":
                opts = ["-preset", "p6", "-rc", "vbr", "-cq", "15", "-b:v", "0"]
            else:
                opts = ["-quality", "quality", "-rc", "cqp", "-qp_i", "15", "-qp_p", "16"]
            ff(
                *args,
                "-c:v",
                name,
                *opts,
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k" if proxy else "320k",
                "-movflags",
                "+faststart",
                out,
                progress=progress,
            )
            if probe(out)["duration"] <= 0:
                raise ValueError("Empty output")
            return
        except ValueError:
            if name == "libx264":
                raise
