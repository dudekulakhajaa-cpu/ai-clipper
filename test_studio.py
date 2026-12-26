import pytest, os, tempfile

os.environ["ZANY_HOME"] = tempfile.mkdtemp()
from pipeline import *
from speech import *
from fastapi.testclient import TestClient
from app import app, db, jobs


def test_api():
    jobs.clear()
    with db:
        db.execute("delete from jobs")
    client = TestClient(app)
    assert client.get("/").status_code == 200
    assert client.post("/new", json={}).status_code == 403
    assert client.get("/status").json()["jobs"] == []
    assert (
        client.post(
            "/upload?name=a.exe", content=b"", headers={"X-Zany": "1"}
        ).status_code
        == 400
    )


def test_paused_job_resume(monkeypatch):
    import app as app_module

    key = "pause-test"
    app_module.jobs[key] = dict(
        id=key,
        source="https://youtu.be/12345678901",
        options={},
        state="Paused",
        step="Paused at checkpoint",
        clips=[],
        render=True,
    )
    submitted = []
    monkeypatch.setattr(app_module.pool, "submit", lambda *args: submitted.append(args))
    client = TestClient(app)
    assert (
        client.post(
            "/job/pause-test/resume",
            json={"clips": [], "options": {}},
            headers={"X-Zany": "1"},
        ).status_code
        == 200
    )
    assert app_module.jobs[key]["state"] == "Queued"
    assert submitted == [(app_module.process, app_module.jobs[key], True)]
    app_module.jobs.pop(key)


def test_3hours():
    c = select(
        [(90, 25, "A"), (80, 27, "B"), (99, 10798, "C")],
        10800,
        dict(length=30, limit=5),
    )
    assert len(c) == 2 and c[0]["end"] == 10800


def test_url():
    assert video_id("https://youtu.be/12345678901?t=6") == "12345678901"
    with pytest.raises(ValueError):
        video_id("https://example.org/12345678901")


def test_disk():
    with pytest.raises(ValueError):
        space(10**18)


def test_corrupt(tmp_path):
    p = tmp_path / "bad.mp4"
    p.write_bytes(b"bad")
    with pytest.raises(ValueError):
        probe(p)


def test_fallback(monkeypatch):
    monkeypatch.setattr("media.ff", lambda *args: (_ for _ in ()).throw(ValueError()))
    assert encoder() == "libx264"


def test_video(tmp_path):
    d = tmp_path
    for k in "Proxies Analysis Audio Transcripts Subtitles Highlights Shorts Reels Previews Thumbnails Long_Videos Metadata".split():
        (d / k).mkdir()
    src = d / "sample.mp4"
    ff(
        "-f",
        "lavfi",
        "-i",
        "testsrc2=s=640x360:r=30:d=24",
        "-f",
        "lavfi",
        "-i",
        "sine=d=24",
        "-af",
        r"volume=0.01:enable=between(t\,0\,11)+gt(t\,13)",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        src,
    )
    o = dict(
        profile="Balanced",
        model="tiny",
        length=5,
        limit=5,
        track=0,
        weights="40,20,15,10,5,10",
        ocr=False,
        layout="Blur",
        minutes=10,
        face=[0, 0.3, 0.2, 0.2],
        font="Nirmala UI",
        size=66,
        burn=True,
        full=False,
        triggers="ace",
    )
    m = probe(src)
    codec = encoder()
    clips = analyze(src, d, m, o, print, codec)
    assert len(clips) == 1 and 11 <= clips[0]["peak"] <= 13
    c = clips[0]
    c["words"] = [
        dict(start=c["start"] + 1, end=c["start"] + 3, text="తెలుగు हिंदी hello")
    ]
    export(src, d, m, o, print, clips, codec)
    assert clips[0]["preview"] == "Shorts/" + next((d / "Shorts").glob("*.mp4")).name
    assert "00:00:01,000 --> 00:00:03,000" in next(
        (d / "Subtitles").glob("*.srt")
    ).read_text(encoding="utf8")
    for folder in ["Shorts", "Reels", "Highlights", "Long_Videos"]:
        p = next((d / folder).glob("*.mp4"))
        v = probe(p)
        expected_width = 1080 if folder in ["Shorts", "Reels"] else m["width"]
        expected_height = 1920 if folder in ["Shorts", "Reels"] else m["height"]
        assert (v["width"], v["height"]) == (expected_width, expected_height)
        assert (
            v["fps"] == 30
            and v["codec"] == "h264"
            and v["audio"] == 1
            and abs(v["duration"] - 5) < 0.1
        )
        streams = json.loads(
            run("ffprobe", "-v", "error", "-show_streams", "-of", "json", p)
        )["streams"]
        assert (
            streams[1]["codec_name"] == "aac"
            and abs(float(streams[0]["duration"]) - float(streams[1]["duration"])) < 0.1
        )
        ff("-xerror", "-i", p, "-f", "null", "-")
