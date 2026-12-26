import pytest, yt_dlp
import media
from pipeline import *


def test_resume(monkeypatch, tmp_path):
    monkeypatch.setattr(media, "ROOT", tmp_path)
    calls = []

    class Fake:
        def __init__(self, params):
            self.params = params

        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def extract_info(self, url):
            calls.append(url)
            assert self.params["continuedl"]
            path = Path(self.params["outtmpl"].replace("%(ext)s", "mp4"))
            part = path.with_suffix(".part")
            if len(calls) == 1:
                part.write_bytes(b"fragment")
                raise ConnectionError()
            assert part.read_bytes() == b"fragment"
            ff("-f", "lavfi", "-i", "color=s=320x240:d=1", path)
            return dict(title="Recovered Test Stream")

    monkeypatch.setattr(yt_dlp, "YoutubeDL", Fake)
    args = ("https://youtu.be/12345678901", 1080, print)
    with pytest.raises(ConnectionError):
        download(*args)
    assert download(*args) == download(*args)
    assert len(calls) == 2
    assert (tmp_path / "Downloads" / "12345678901" / "1080" / "title.txt").read_text(
        encoding="utf8"
    ) == "Recovered Test Stream"


@pytest.mark.parametrize("mode", ["Full HUD", "Face top", "Floating", "Center", "Blur"])
def test_layout(mode, tmp_path):
    path = tmp_path / "layout.mp4"
    encode(
        [
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=1280x960:r=60:d=0.3",
            "-vf",
            layout(dict(layout=mode, face=[0.1, 0.2, 0.25, 0.3])) + ",setsar=1",
        ],
        path,
        "libx264",
    )
    info = probe(path)
    assert (info["height"], info["width"], info["fps"]) == (1920, 1080, 60)


def test_timeline(tmp_path):
    d = tmp_path
    for k in "Proxies Analysis Audio Transcripts Subtitles Highlights Shorts Reels Previews Thumbnails Long_Videos Metadata".split():
        (d / k).mkdir()
    src = d / "sample.mp4"
    ff(
        "-f",
        "lavfi",
        "-i",
        "testsrc2=s=480x270:r=24:d=12",
        "-f",
        "lavfi",
        "-i",
        "sine=d=12",
        "-c:v",
        "libx264",
        src,
    )
    from camera import detect

    assert detect(src, 12) is None
    o = dict(profile="Balanced", length=5, limit=1, layout="Center", minutes=10)
    cuts = select([(90, 8, "motion"), (80, 1, "reaction phrase")], 12, o)
    cuts[0]["group"] = "Funny"
    export(src, d, probe(src), o, print, cuts, encoder())
    assert probe(d / "Long_Videos/Funny.mp4")["duration"] >= 4.9
    assert len(list((d / "Shorts").glob("*.mp4"))) == 1
    assert len(list((d / "Previews").glob("*.mp4"))) == 1
    assert all(c["preview"] for c in cuts)
    preview = probe(next((d / "Previews").glob("*.mp4")))
    assert (preview["width"], preview["height"]) == (540, 960)
    assert abs(probe(d / "Long_Videos/ZANYISLIVE.mp4")["duration"] - 14) < 0.2
    assert len(json.loads((d / "Metadata/channel.json").read_text())["chapters"]) == 3


def test_script():
    from speech import display

    assert display("అయ్యో भाई ZANY", dict(script="Roman mixed")) == "ayyo bhAI ZANY"
    assert display("bro", dict(muteWords="bro")) == "****"
