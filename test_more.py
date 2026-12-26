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
            path = Path(self.params["outtmpl"].replace("%(format_id)s", "1").replace("%(ext)s", "mp4"))
            path.parent.mkdir(exist_ok=True)
            if len(calls) > 2:
                return {"title":"Recovered Test Stream", "requested_downloads": [{"filepath": str(path)}]}
            part = path.with_suffix(".part")
            if len(calls) == 1:
                part.write_bytes(b"fragment")
                raise ConnectionError()
            assert part.read_bytes() == b"fragment"
            ff("-f", "lavfi", "-i", "color=s=320x240:d=1", path)
            return {"title":"Recovered Test Stream", "requested_downloads": [{"filepath": str(path)}]}

    monkeypatch.setattr(yt_dlp, "YoutubeDL", Fake)
    args = ("https://youtu.be/12345678901", print)
    with pytest.raises(ConnectionError):
        download(*args)
    assert download(*args) == download(*args)
    assert len(calls) == 3
    assert (tmp_path / "Downloads/12345678901/best/1/title.txt").read_text(encoding="utf8") == "Recovered Test Stream"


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
    existing = [c["preview"] for c in cuts]
    cuts[0].update(position=0, keep=False, episode=True)
    cuts[1].update(position=1, episode=True)
    o["hook"] = False
    export(src, d, probe(src), o, print, cuts, "libx264", "long")
    assert [c["preview"] for c in cuts] == existing
    manifest = (d / "Long_Videos/cuts.txt").read_text().splitlines()
    assert "motion" in manifest[0] and "reaction" in manifest[1]
    chapters = json.loads((d / "Metadata/channel.json").read_text())["chapters"]
    assert chapters == ["00:00  motion", "00:05  reaction phrase"]


def test_script():
    from speech import display

    assert display("అయ్యో भाई ZANY", dict(script="Roman mixed")) == "ayyo bhAI ZANY"
    assert display("bro", dict(muteWords="bro")) == "****"

@pytest.mark.parametrize("height,rate", [(1080, "60000/1001"), (1440, "60"), (2160, "60")])
def test_native_export(tmp_path, height, rate):
    width = height * 16 // 9
    for folder in "Highlights Shorts Reels Thumbnails Long_Videos Metadata".split():
        (tmp_path / folder).mkdir()
    src = tmp_path / "native.mp4"
    ff("-f", "lavfi", "-i", f"testsrc2=s={width}x{height}:r={rate}:d=0.2",
       "-preset", "ultrafast", "-c:v", "libx264", src)
    options = dict(profile="CPU only", layout="Blur", limit=1, minutes=1)
    cuts = [dict(start=0, end=0.2, keep=True, reason="Test", words=[])]
    export(src, tmp_path, probe(src), options, print, cuts, "libx264")
    for folder in ["Highlights", "Shorts", "Reels", "Long_Videos"]:
        result = probe(next((tmp_path / folder).glob("*.mp4")))
        expected = (height, width) if folder in ["Shorts", "Reels"] else (width, height)
        assert (result["width"], result["height"]) == expected
        assert result["fps"] == pytest.approx(float(Fraction(rate)), rel=0.001)


def test_best_download(tmp_path, monkeypatch):
    monkeypatch.setattr(media, "ROOT", tmp_path)
    video = tmp_path / "source.mp4"
    audio = tmp_path / "source.m4a"
    ff("-f", "lavfi", "-i", "color=s=2560x1440:r=60:d=0.2", video)
    ff("-f", "lavfi", "-i", "sine=d=0.2", audio)

    class Offline(yt_dlp.YoutubeDL):
        def __init__(self, params):
            super().__init__({**params, "enable_file_urls": True})

        def extract_info(self, url):
            formats = [
                dict(format_id=key, url=video.as_uri(), width=h*16//9, height=h,
                     fps=fps, vbr=br, vcodec="avc1", acodec="none", ext="mp4")
                for key, h, fps, br in [
                    ("low", 1080, 60, 30000), ("slow", 1440, 30, 20000),
                    ("fast", 1440, 60, 5000), ("best", 1440, 60, 10000)]
            ]
            formats.append(dict(format_id="audio", url=audio.as_uri(), ext="m4a",
                                acodec="mp4a", vcodec="none"))
            return self.process_ie_result(dict(id="12345678901", title="Test", formats=formats,
                                               extractor="test", extractor_key="Test", webpage_url=url))

    monkeypatch.setattr(yt_dlp, "YoutubeDL", Offline)
    path = download("https://youtu.be/12345678901", print)
    assert path.parent.name == "best+audio"
    assert probe(path)["audio"] == 1
    assert download("https://youtu.be/12345678901", print) == path
