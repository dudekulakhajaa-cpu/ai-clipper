from media import *
import sqlite3, threading, uuid, time, webbrowser, sys
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from concurrent.futures import ThreadPoolExecutor

app = FastAPI(docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "testserver"])
pool = ThreadPoolExecutor(1)
db = sqlite3.connect(ROOT / "queue.db", check_same_thread=False)
db.execute("create table if not exists jobs(id text primary key,data text)")
jobs = {i: json.loads(d) for i, d in db.execute("select * from jobs")}
lock = threading.RLock()
codec = encoder()
for j in jobs.values():
    if j["state"] in ["Working", "Queued", "Pausing", "Stopping"]:
        j["state"] = "Interrupted"


class PauseRequested(Exception):
    pass


def save(j, **kw):
    with lock, db:
        j.update(kw)
        jobs[j["id"]] = j
        db.execute("insert or replace into jobs values(?,?)", (j["id"], json.dumps(j)))


def enqueue(j, render=False):
    with lock:
        ticket = time.time_ns()
        save(j, state="Queued", step="Waiting", render=render, ticket=ticket)
        pool.submit(process, j, render, ticket)


def process(j, render, ticket):
    with lock:
        if (jobs.get(j["id"]) is not j or j["state"] != "Queued"
                or j["ticket"] != ticket):
            return
        save(j, state="Working", step="Starting")
    try:
        run_project(j, render)
    finally:
        with lock:
            if j["state"] in ("Pausing", "Stopping"):
                paused = j["state"] == "Pausing"
                save(j, state="Paused" if paused else "Unqueued",
                     step="Paused at checkpoint" if paused else "Removed from queue")


def run_project(j, render):
    folder = ROOT / j["id"]
    try:
        for key in "Original Proxies Audio Analysis Transcripts Highlights Shorts Reels Previews Long_Videos Subtitles Thumbnails Metadata Logs".split():
            (folder / key).mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        save(j, state="Error", step=str(exc))
        return
    last_update = 0

    def status(msg):
        nonlocal last_update
        if j["state"] in ("Pausing", "Stopping"):
            raise PauseRequested()
        if msg.startswith("Download ") and time.monotonic() - last_update < 1:
            return
        last_update = time.monotonic()
        save(j, step=msg)
        with (folder / "Logs" / "events.txt").open("a", encoding="utf8") as f:
            print(time.ctime(), msg, file=f)

    try:
        status("Checking available formats" if j["source"].startswith("https:") else "Opening recording")
        o = j["options"]
        if o["model"] not in ("off", "tiny", "base", "small", "large-v3", "turbo"):
            raise ValueError("Unknown speech model")
        if not (0 <= o["limit"] and o["minutes"] > 0 and 1 <= o["length"] <= 180):
            raise ValueError(
                "Choose a positive timeline length, nonnegative count and 1–180 second cuts."
            )
        src = (
            Path(j["source"])
            if not j["source"].startswith("https:")
            else download(j["source"], status, o.get("chat", False))
        )
        if (
            not src.is_absolute()
            or str(src).startswith(("\\\\", "//"))
            or not src.is_file()
        ):
            raise ValueError(
                "Provide an existing local drive path or HTTPS YouTube URL"
            )
        if src.suffix.lower() not in [".mp4", ".mov", ".webm", ".mkv"]:
            raise ValueError("Unsupported format")
        status("Checking recording")
        info = probe(src)
        (folder / "Original" / "source.txt").write_text(str(src), encoding="utf8")
        title = src.stem
        if j["source"].startswith("https:"):
            title_file = src.parent / "title.txt"
            if title_file.is_file():
                title = title_file.read_text(encoding="utf8").strip() or title
        save(j, info=info, name=title)
        import pipeline

        if not render:
            save(j, clips=pipeline.analyze(src, folder, info, o, status, codec))
        if render or (o.get("auto") and j["clips"]):
            save(j, render=True)
            import copy

            rendered = copy.deepcopy(j["clips"])
            target = j.get("target", "all")
            pipeline.export(src, folder, info, o, status, rendered, codec, target)
            if target != "clips":
                save(j, timeline=time.time_ns() // 1000000)
            save(j, clips=rendered)
        save(
            j,
            state="Ready",
            step="Review highlights"
            if j["clips"]
            else "No peaks found. Add a manual cut.",
        )
    except PauseRequested:
        return
    except Exception as e:
        import traceback

        if j["state"] in ("Pausing", "Stopping"):
            return
        (folder / "Logs" / "error.txt").write_text(
            traceback.format_exc(), encoding="utf8"
        )
        save(j, state="Error", step=str(e))


@app.middleware("http")
async def guard(req: Request, call_next):
    if req.headers.get("sec-fetch-site", "same-origin") not in [
        "same-origin",
        "none",
    ] or (req.method == "POST" and req.headers.get("x-zany") != "1"):
        return JSONResponse({}, 403)
    return await call_next(req)


@app.get("/")
def home():
    return FileResponse("index.html")


@app.get("/bundle.js")
def bundle():
    return FileResponse("bundle.js")


@app.get("/status")
def state():
    gpu = ""
    try:
        gpu = (
            run(
                "nvidia-smi",
                "--query-gpu=name,memory.free,utilization.gpu",
                "--format=csv,noheader",
            )
            .decode()
            .strip()
        )
    except OSError:
        pass
    except ValueError:
        pass
    with lock:
        return dict(
            gpu=gpu,
            cpu=psutil.cpu_percent(),
            ram=psutil.virtual_memory().percent,
            free=round(shutil.disk_usage(ROOT).free / 1e9, 1),
            codec=codec,
            root=str(ROOT),
            models=[
                p.name.split("--")[-1]
                for p in (Path.home() / ".cache/huggingface/hub").glob(
                    "models--*whisper*"
                )
                if list(p.glob("snapshots/*/model.bin"))
            ],
            total=sum(
                bool(c.get("preview")) for job in jobs.values() for c in job["clips"]
            ),
            jobs=list(jobs.values())[::-1],
        )


@app.post("/upload")
async def upload(req: Request, name: str):
    ext = Path(name).suffix.lower()
    if ext not in [".mov", ".mkv", ".mp4", ".webm"]:
        raise HTTPException(400)
    space(int(req.headers.get("content-length", 0)))
    p = ROOT / "Imports" / uuid.uuid4().hex / Path(name).name
    p.parent.mkdir(parents=True)
    try:
        with p.open("xb") as f:
            async for chunk in req.stream():
                f.write(chunk)
    except BaseException:
        p.unlink(missing_ok=True)
        raise
    return str(p)


@app.post("/new")
def new(data: dict):
    workflow = data.get("workflow", "all")
    if workflow not in ("all", "clips", "long", "review"):
        raise HTTPException(400)
    if workflow == "review":
        data["options"]["auto"] = False
    source = data["source"].strip().strip('"')
    name = (
        Path(source).stem
        if not source.startswith("https:")
        and not source.startswith("\\\\")
        and not source.startswith("//")
        else source
    )
    j = dict(
        id=uuid.uuid4().hex[:12],
        source=source,
        options=data["options"],
        state="Queued",
        step="Waiting",
        clips=[],
        name=name,
        workflow=workflow,
        target="clips" if workflow == "review" else workflow,
    )
    enqueue(j)
    return j["id"]


@app.post("/job/{key}/{action}")
def edit(key: str, action: str, data: dict):
    with lock:
        if key not in jobs:
            raise HTTPException(404)
        j = jobs[key]
        state = j["state"]
        if action == "open":
            os.startfile(ROOT / key)
        elif action == "remove" and state not in ("Working", "Pausing", "Stopping"):
            with db:
                db.execute("delete from jobs where id=?", (key,))
            del jobs[key]
        elif action in ("pause", "unqueue") and state == "Working":
            save(j, state="Pausing" if action == "pause" else "Stopping",
                 step="Waiting for next checkpoint")
        elif action == "pause" and state == "Queued":
            save(j, state="Paused", step="Paused before starting")
        elif action == "unqueue" and state in ("Queued", "Paused"):
            save(j, state="Unqueued", step="Removed from queue")
        elif action == "resume" and state in ("Paused", "Unqueued", "Interrupted", "Error"):
            enqueue(j, j.get("render", False))
        elif state in ["Ready", "Error", "Interrupted"] and action in ("save", "export", "retry", "reanalyze"):
            if action in ("export", "reanalyze"):
                target = data.get("target", "all") if action == "export" else j.get("workflow", "all")
                if action == "reanalyze" and target == "review":
                    target = "clips"
                    data["options"]["auto"] = False
                if target not in ("all", "long", "clips"):
                    raise HTTPException(400)
                j["target"] = target
            if action in ["save", "export"]:
                save(j, clips=data["clips"], options=data["options"])
            if action in ["export", "retry", "reanalyze"]:
                render = action == "export" or (
                    action == "retry" and j.get("render", False)
                )
                j["options"] = data["options"]
                enqueue(j, render)
        else:
            raise HTTPException(409)
    return True


@app.get("/original/{key}")
def original(key: str):
    if key not in jobs or not jobs[key].get("info"):
        raise HTTPException(404)
    record = ROOT / key / "Original" / "source.txt"
    if not record.is_file():
        raise HTTPException(404)
    path = Path(record.read_text(encoding="utf8"))
    if path.suffix.lower() not in {".mp4", ".webm", ".mkv", ".mov"} or not path.is_file():
        raise HTTPException(404)
    return FileResponse(path)


@app.get("/files/{key}/{path:path}")
def files(key: str, path: str):
    if key not in jobs:
        raise HTTPException(404)
    p = (ROOT / key / path).resolve()
    if not p.is_relative_to(ROOT / key) or not p.is_file():
        raise HTTPException(404)
    return FileResponse(p)


if __name__ == "__main__":
    import uvicorn

    if "--quiet" not in sys.argv:
        threading.Timer(2, lambda: webbrowser.open("http://127.0.0.1:8731")).start()
    uvicorn.run(app, host="127.0.0.1", port=8731)
