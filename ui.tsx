import React, { useState as state, useEffect as effect, useRef } from "react";
import { createRoot } from "react-dom/client";
import Journal from "./Journal";
const initial = {
  auto: true,
  script: "Original",
  case: "Original",
  color: "#FFFF00",
  muteWords: "",
  margin: 20,
  translate: false,
  hook: true,
  autoFace: false,
  chat: false,
  profile: "Balanced",
  model: "tiny",
  layout: "Blur",
  length: 32,
  minutes: 10,
  limit: 5,
  track: 0,
  ocr: false,
  full: false,
  burn: true,
  llm: false,
  feed: [0.69, 0, 0.31, 0.35],
  face: [0, 0.45, 0.24, 0.27],
  names: "ZANYISLIVE,Khaja",
  prompt: "CS2 FACEIT AWP Deagle Khaja ZANYISLIVE",
  triggers:
    "ace,clutch,headshot,one tap,insane,let's go,oh my god,no way,bro,hacker,what the hell,nice shot,mawa,mama,anna,rey,arey,ayyo,ammo,vammo,baboi,enti ra,em shot ra,adirindi,champesa,dengesa,mass ra,bhai,kya hua,kya shot hai,arre bhai,op bro,అయ్యో,అమ్మో,भाई,क्या हुआ,haha,lol",
  dictionary: "",
  font: "Nirmala UI",
  size: 66,
  weights: "40,20,15,10,5,10",
};
async function api(path, body?) {
  let r = await fetch(
    "/" + path,
    body === undefined
      ? {}
      : {
          method: "POST",
          headers: {
            "X-Zany": "1",
            "Content-Type":
              body instanceof File
                ? "application/octet-stream"
                : "application/json",
          },
          body: body instanceof File ? body : JSON.stringify(body),
        },
  );
  if (!r.ok) throw Error((await r.text()) || r.statusText);
  return r.json();
}
function Studio() {
  const [mode, setMode] = state("clips");
  const [workflow, chooseWorkflow] = state("all");
  const [s, S] = state<any>({ jobs: [] }),
    [id, I] = state(""),
    [page, Page] = state(
      ["home", "upload", "downloads", "settings"].includes(window.location.hash.slice(1))
        ? window.location.hash.slice(1)
        : "home",
    ),
    [o, O] = state({ ...initial, ...JSON.parse(localStorage.prefs || "{}") }),
    [url, U] = state(""),
    [err, E] = state(""),
    [cuts, C] = state<any[]>([]),
    [index, X] = state(0),
    [previewError, PreviewError] = state(false),
    v = useRef<HTMLVideoElement>(null),
    [region, R] = state("feed"),
    drag = useRef<any>(null);
  const [fallback, setFallback] = state("");
  const j = s.jobs.find((x) => x.id === id),
    c = cuts[index],
    ready = j?.state === "Ready",
    file = "/files/" + id + "/";
  effect(() => {
    const refresh = () =>
      api("status")
        .then(S)
        .catch(() => E("Server disconnected"));
    refresh();
    let t = setInterval(refresh, 2200);
    return () => clearInterval(t);
  }, []);
  effect(() => {
    const syncPage = () => {
      const next = window.location.hash.slice(1);
      if (["home", "upload", "downloads", "settings"].includes(next)) Page(next);
    };
    window.addEventListener("hashchange", syncPage);
    return () => window.removeEventListener("hashchange", syncPage);
  }, []);
  effect(() => {
    if (j) {
      setFallback("");
      O({ ...initial, ...j.options });
      C(j.clips);
      X(0);
    }
  }, [id, j?.state, j?.clips[0]?.preview]);
  effect(() => {
    if (j) setMode(["long","review"].includes(j.workflow) ? j.workflow : "clips");
  }, [j?.id]);
  effect(() => {
    PreviewError(false);
  }, [id, index]);
  function set(k, value) {
    let next = { ...o, [k]: value };
    O(next);
    localStorage.prefs = JSON.stringify(next);
  }
  function change(p) {
    C(cuts.map((a, i) => (i === index ? { ...a, ...p } : a)));
  }
  async function submit(list) {
    try {
      for (let input of list) {
        E("Importing…");
        let source =
          typeof input === "string"
            ? input
            : await api("upload?name=" + encodeURIComponent(input.name), input);
        I(await api("new", { source, options: o, workflow }));
        E("");
      }
      U("");
      Page("downloads");
      window.location.hash = "downloads";
    } catch (e) {
      E(String(e));
    }
  }
  async function action(a, target="all") {
    try {
      await api("job/" + id + "/" + a, { clips: cuts, options: o, target });
      E(a === "save" ? "Saved" : "");
      S(await api("status"));
    } catch (e) {
      E(String(e));
    }
  }
  async function manage(job, command) {
    if (command === "remove" && !confirm(
      "Remove " + (job.name || job.source) + " from your library? Project settings and cut edits will be lost. Recordings, exports and journal entries stay on disk."
    )) return;
    try {
      await api("job/" + job.id + "/" + command, {});
      if (command === "remove" && id === job.id) I("");
      E("");
      S(await api("status"));
    } catch (e) {
      E("Could not update project. Check its current status and try again. " + String(e));
    }
  }
  function controls(job) {
    const busy = ["Pausing", "Stopping"].includes(job.state);
    const active = ["Working", "Queued"].includes(job.state);
    return <>
      {active && <button onClick={() => manage(job, "pause")}>Pause</button>}
      {(active || job.state === "Paused") &&
        <button onClick={() => manage(job, "unqueue")}>Unqueue</button>}
      {["Paused", "Unqueued", "Interrupted", "Error"].includes(job.state) &&
        <button onClick={() => manage(job, "resume")}>
          {job.state === "Unqueued" ? "Add to queue" : job.state === "Error" ? "Retry" : "Resume"}
        </button>}
      {!busy && job.state !== "Working" &&
        <button style={{color:"#ffa898"}} onClick={() => manage(job, "remove")}>Remove project</button>}
    </>;
  }
  const waiting = s.jobs.filter(x => x.state === "Queued").sort((a,b) => a.ticket - b.ticket);
  const running = s.jobs.filter(x => ["Working", "Stopping", "Pausing"].includes(x.state));
  function queueRow(job, index) {
    return <section key={job.id} style={{overflowWrap:"anywhere"}}>
      <small>{job.state === "Queued" ? "#" + (index+1) + " · " : ""}{job.state} · {job.source.startsWith("https:") ? "YouTube" : "Local file"}</small>
      <h3>{job.name || job.source}</h3>
      <p className="muted">{job.step}</p>
      <button onClick={() => { I(job.id); window.location.hash = "home"; }}>View project</button>
      {controls(job)}
    </section>;
  }
  function field(k, label, opts?) {
    return (
      <label key={k}>
        {label}
        {opts ? (
          <select
            value={o[k]}
            onChange={(e) =>
              set(
                k,
                typeof o[k] === "number" ? +e.target.value : e.target.value,
              )
            }
          >
            {opts.map((x) => {
              const value = Array.isArray(x) ? x[0] : x;
              const text = Array.isArray(x) ? x[1] : x || "Original";
              return (
                <option key={value} value={value}>
                  {text}
                </option>
              );
            })}
          </select>
        ) : typeof o[k] === "boolean" ? (
          <input
            type="checkbox"
            checked={o[k]}
            onChange={(e) => set(k, e.target.checked)}
          />
        ) : (
          <input
            value={o[k]}
            type={typeof o[k] === "number" ? "number" : "text"}
            onChange={(e) =>
              set(
                k,
                typeof o[k] === "number" ? +e.target.value : e.target.value,
              )
            }
          />
        )}
      </label>
    );
  }
  function point(e) {
    let b = e.currentTarget.getBoundingClientRect();
    return [(e.clientX - b.left) / b.width, (e.clientY - b.top) / b.height];
  }
  effect(() => {
    function hot(e) {
      let player = v.current;
      if (
        !player ||
        ["INPUT", "SELECT", "BUTTON", "TEXTAREA"].includes(e.target.tagName)
      )
        return;
      if (e.key === " ") {
        e.preventDefault();
        player.paused ? player.play() : player.pause();
      }
      if (e.key === "ArrowRight") seek(player.currentTime + 1);
      if (e.key === "ArrowLeft") seek(player.currentTime - 1);
      if (mode === "clips" && c && ["i", "o"].includes(e.key))
        change({
          [e.key === "i" ? "start" : "end"]:
            Math.round(player.currentTime * 100) / 100,
        });
    }
    window.addEventListener("keydown", hot);
    return () => window.removeEventListener("keydown", hot);
  });
  function seek(t) {
    if (v.current) v.current.currentTime = t;
  }
  const order = cuts.map((_, i) => i).sort((a,b) =>
    (cuts[a].position ?? Infinity) - (cuts[b].position ?? Infinity) || cuts[a].start - cuts[b].start);
  const episode = order.map(i => cuts[i]).filter(x => x.episode ?? x.keep);
  const seconds = episode.reduce((n,x) => n + x.end - x.start, 0) +
    (o.hook && episode.length > 1 ? Math.min(4, episode[0].end - episode[0].start) : 0);
  function move(i, step) {
    const next = [...order];
    [next[i],next[i+step]] = [next[i+step],next[i]];
    C(cuts.map((cut,k) => ({...cut,position:next.indexOf(k)})));
  }
  function stepFrame(direction) {
    const player = v.current;
    player.pause();
    seek(Math.max(0, player.currentTime + direction / (fallback === id ? 15 : j.info.fps)));
  }
  return (
    <>
      <header>
        <strong>
          ◢ ZANY <span>AI CLIPPER</span>
        </strong>
        <nav aria-label="Main navigation">
          {[
            ["home", "Home"],
            ["upload", "Add source"],
            ["downloads", "Downloads"],
            ["settings", "Settings"],
          ].map(([key, label]) => (
            <button
              key={key}
              className={page === key ? "active" : ""}
              aria-current={page === key ? "page" : undefined}
              onClick={() => {
                Page(key);
                window.location.hash = key;
              }}
            >
              {label}
            </button>
          ))}
        </nav>
        <small>
          {s.codec}　 CPU {s.cpu}%　 RAM {s.ram}%　 {s.free} GB free
        </small>
      </header>
      <main className={page === "home" ? "" : "single"}>
        <aside hidden={page !== "home"}>
          <h4>VIDEO LIBRARY</h4>
          <button
            onClick={() => {
              I("");
              O({ ...initial, ...JSON.parse(localStorage.prefs || "{}") });
              Page("upload");
              window.location.hash = "upload";
            }}
          >
            + New project
          </button>
          {s.jobs.map((x) => (
            <button
              className={x.id === id ? "on" : ""}
              key={x.id}
              onClick={() => I(x.id)}
            >
              {x.name || x.source}
              <small>
                {x.state} · {x.clips.length} cuts
              </small>
            </button>
          ))}
          <h4>LOCAL ENGINE</h4>
          <small>
            {s.gpu || "CPU"}
            <br />
            {s.root}
            <br />
            {s.total} Shorts ·{" "}
            {s.models?.join(", ") || "No cached Whisper models detected"}
          </small>
        </aside>
        <article>
          <small>
            {page === "home"
              ? "ZANYISLIVE　 /　 CS2 STUDIO"
              : page === "upload"
                ? "CREATE A PROJECT"
                : page === "downloads" ? "LOCAL ENGINE" : "PREFERENCES"}
          </small>
          <h1>
            {page === "home"
              ? j?.name || "Your clipping workspace"
              : page === "upload"
                ? "Add source"
                : page === "downloads" ? "Download queue"
                : "Studio settings"}
          </h1>
          {page === "home" && !j && (
            <section className="welcome">
              <h2>Turn your recordings into shareable moments.</h2>
              <p>
                Start from a local recording or an authorized YouTube video.
                Review every cut before exporting.
              </p>
              <button
                className="go"
                onClick={() => {
                  Page("upload");
                  window.location.hash = "upload";
                }}
              >
                Create a project
              </button>
              <div className="stats">
                <div>
                  <strong>{s.jobs.length}</strong>
                  <small>Projects</small>
                </div>
                <div>
                  <strong>
                    {s.jobs.filter((job) => job.state === "Ready").length}
                  </strong>
                  <small>Ready to review</small>
                </div>
                <div>
                  <strong>{s.jobs.filter((job) => ["Queued", "Working", "Paused"].includes(job.state)).length}</strong>
                  <small>In progress</small>
                </div>
              </div>
            </section>
          )}
          {page === "downloads" && <>
            <p>{running.length} active · {waiting.length} waiting</p>
            <p className="muted">Downloads and local processing share one queue. Active jobs pause or stop at the next checkpoint. Resume adds a project to the end.</p>
            <button className="go" onClick={() => window.location.hash = "upload"}>Add source</button>
            {running.map(queueRow)}
            {waiting.map(queueRow)}
            {!running.length && !waiting.length && <p>Queue is empty.</p>}
            {["Paused", "Unqueued", "Interrupted", "Error", "Ready"].map(status => {
              const rows = s.jobs.filter(x => x.state === status);
              return rows.length ? <React.Fragment key={status}>
                <h2>{status === "Ready" ? "Completed" : status} · {rows.length}</h2>
                {rows.map(queueRow)}
              </React.Fragment> : null;
            })}
          </>}
          {page === "upload" && (
            <section
              onDrop={(e) => {
                e.preventDefault();
                submit([...e.dataTransfer.files]);
              }}
              onDragOver={(e) => e.preventDefault()}
            >
              <h2>Choose your source</h2>
              <label>Project workflow
                <select value={workflow} onChange={e => chooseWorkflow(e.target.value)}>
                  <option value="all">Clipping + Long-form Video</option>
                  <option value="clips">Clipping</option>
                  <option value="long">Long-form Video</option>
                  <option value="review">Gameplay Review</option>
                </select>
              </label>
              {workflow === "review" ? <p>Analyze the recording for review without automatically exporting videos.</p>
                : field("auto", "ZANY Auto Mode")}
              <p>
                Downloads prefer the highest available resolution and the highest frame rate at that resolution. Local files are copied into your
                project cache.
              </p>
              <input
                aria-label="Video URL or file path"
                placeholder="Paste an authorized YouTube video URL or local file path"
                value={url}
                onChange={(e) => U(e.target.value)}
              />
              <p>
                Or choose/drop one or more video files. Supported formats:
                MP4, MOV, MKV and WebM.
              </p>
              <input
                type="file"
                multiple
                accept=".mp4,.mov,.mkv,.webm"
                aria-label="Choose local video files"
                onChange={(e) => submit(Array.from(e.target.files))}
              />
              <button
                className="go"
                disabled={!url.trim()}
                onClick={() => submit([url])}
              >
                Add to queue
              </button>
              <p className="muted">
                Projects run one at a time. You can queue multiple sources and
                pause a running project to let the next one proceed.
              </p>
            </section>
          )}
          {page === "home" && j && (
            <>
              <p>
                {j.state}　 {j.step}
                <br />
                <a
                  style={{ color: "#71bfff" }}
                  href={file + "Logs/events.txt"}
                  target="_blank"
                  rel="noreferrer"
                >
                  Processing log
                </a>
                {ready && (j.timeline || (!j.target && j.clips.some((a) => a.preview))) && (
                  <>
                    　
                    <a
                      style={{ color: "#71bfff" }}
                      href={file + "Metadata/channel.json"}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Titles & chapters
                    </a>
                  </>
                )}
              </p>
              <button onClick={() => action("open")}>
                Open project folder
              </button>
              {controls(j)}
            </>
          )}
          {err && <p className="warn">{err}</p>}
          {page === "home" && ready && (
            <section>
              <nav aria-label="Project tools">
                {[["clips","Clipping"],["long","Long-form Video"],["review","Gameplay Review"]].map(([key,label]) =>
                  <button key={key} className={mode===key ? "active" : ""} aria-pressed={mode===key}
                    onClick={() => {v.current.playbackRate = 1; setMode(key)}}>{label}</button>)}
              </nav>
              <p>Source · {j.info.width} × {j.info.height} · {Number(j.info.fps.toFixed(3))} fps</p>
              {fallback === id && <p className="warn">Original playback unavailable. Showing a 15 fps preview. Exports still use the original.</p>}
              <video
                ref={v}
                controls
                src={fallback === id ? file + "Proxies/review.mp4" : "/original/" + id}
                onError={() => setFallback(id)}
                onLoadedMetadata={() => seek(c?.start || 0)}
              />
              {mode === "review" && <>
                <h3>Review the duel</h3>
                <button onClick={() => stepFrame(-1)}>−1 frame</button>
                <button onClick={() => stepFrame(1)}>+1 frame</button>
                {[0.25,0.5,1].map(rate => <button key={rate} onClick={() => {
                  v.current.playbackRate = rate;
                  v.current.play();
                }}>{rate}×</button>)}
                <button onClick={() => {seek(Math.max(0,v.current.currentTime-5));v.current.play()}}>Replay last 5s</button>
              </>}
              {mode === "long" && <>
                <h3>Episode timeline · {episode.length} segments</h3>
                <div className="grid">{field("minutes","Maximum minutes")}{field("hook","Preview first segment")}</div>
                <p>Estimated length · {Math.ceil(Math.min(seconds, o.minutes*60))}s
                  {seconds > o.minutes*60 && " · The time limit trims this timeline."}</p>
                <small>Choose segments and arrange the playback order. Edit start and end times in Clipping.</small>
                {order.map((i,n) => <div key={i}>
                  <label><input type="checkbox" checked={cuts[i].episode ?? cuts[i].keep}
                    onChange={e => C(cuts.map((cut,k)=> k===i ? {...cut,episode:e.target.checked} : cut))}/>
                    {n+1}. {cuts[i].reason}</label>
                  <button onClick={()=>{X(i);seek(cuts[i].start)}}>{cuts[i].start}s – {cuts[i].end}s</button>
                  <button disabled={!n} onClick={()=>move(n,-1)}>Move up</button>
                  <button disabled={n===order.length-1} onClick={()=>move(n,1)}>Move down</button>
                </div>)}
                <button onClick={()=>action("save")}>Save timeline</button>
                <button className="go" disabled={!episode.length || o.minutes<=0}
                  onClick={()=>action("export","long")}>Export long-form video</button>
                {j.timeline && <details><summary>Last exported video</summary>
                  <video controls src={file+"Long_Videos/ZANYISLIVE.mp4?v="+j.timeline}/>
                </details>}
              </>}
              <div>
                {mode === "clips" && cuts.map((a, i) => (
                  <button
                    className={index === i ? "on" : ""}
                    key={i}
                    onClick={() => {
                      X(i);
                      seek(a.start);
                    }}
                  >
                    {a.keep ? "" : "× "}
                    {a.score} pts · {a.start}s
                  </button>
                ))}
                <button
                  onClick={() => {
                    let start = Math.max(0, Math.floor(v.current.currentTime) - (mode==="review" ? 5 : 0));
                    v.current.playbackRate = 1;
                    setMode("clips");
                    X(cuts.length);
                    C([
                      ...cuts,
                      {
                        start,
                        end: Math.min(start + o.length, j.info.duration),
                        score: 0,
                        reason: "Manual",
                        words: [],
                        keep: true,
                      },
                    ]);
                  }}
                >
                  {mode==="review" ? "Clip this moment" : "＋ Cut here"}
                </button>
              </div>
              {mode !== "long" && <Journal key={id} job={id} player={v} seek={seek} clip={c} mode={mode} />}
              {mode === "clips" && <>
              {c && (
                <>
                  <h3>{c.reason}</h3>
                  <label>
                    Compilation
                    <select
                      value={c.group || "General"}
                      onChange={(e) => change({ group: e.target.value })}
                    >
                      {[
                        "General",
                        "Funny",
                        "Kills",
                        "Clutches",
                        "Fails",
                        "Team",
                        "Rage",
                        "Wholesome",
                        "Comeback",
                        "Skill",
                      ].map((g) => (
                        <option key={g}>{g}</option>
                      ))}
                    </select>
                  </label>
                  {["start", "end"].map((k) => (
                    <label key={k}>
                      {k} (s)
                      <input
                        type="number"
                        step=".1"
                        value={c[k]}
                        onChange={(e) => {
                          change({ [k]: +e.target.value });
                          seek(+e.target.value);
                        }}
                      />
                    </label>
                  ))}
                  <button onClick={() => change({ keep: !c.keep })}>
                    {c.keep ? "Reject" : "Restore"}
                  </button>
                  <details open>
                    <summary>
                      Subtitle editor · orange indicates low confidence
                    </summary>
                    {c.words.map((w, i) => (
                      <div className="row" key={i}>
                        {["start", "end", "text"].map((k) => (
                          <input
                            key={k}
                            className={w.p < 0.6 ? "warn" : ""}
                            value={w[k]}
                            type={k === "text" ? "text" : "number"}
                            step=".01"
                            onFocus={() => seek(w.start)}
                            onChange={(e) =>
                              change({
                                words: c.words.map((b, n) =>
                                  n === i
                                    ? {
                                        ...b,
                                        [k]:
                                          k === "text"
                                            ? e.target.value
                                            : +e.target.value,
                                      }
                                    : b,
                                ),
                              })
                            }
                          />
                        ))}
                        <button
                          onClick={() =>
                            change({ words: c.words.filter((_, n) => n !== i) })
                          }
                        >
                          ×
                        </button>
                      </div>
                    ))}
                    <button
                      onClick={() =>
                        change({
                          words: [
                            ...c.words,
                            {
                              start: v.current.currentTime,
                              end: v.current.currentTime + 1,
                              text: "Caption",
                              p: 1,
                            },
                          ],
                        })
                      }
                    >
                      ＋ Caption at playhead
                    </button>
                  </details>
                </>
              )}
              {c && (
                <details>
                  <summary>
                    Vertical preview {c.preview ? (c.preview.startsWith("Shorts/") ? "· full export" : "· 540 × 960") : "· pending export"}
                  </summary>
                  {!c.preview ? (
                    <p className="muted">
                      Export accepted cuts to build a vertical preview for every
                      cut.
                    </p>
                  ) : previewError ? (
                    <p className="warn">
                      Preview could not be loaded. Export this project again
                      to rebuild it.
                    </p>
                  ) : (
                    <video
                      controls
                      preload="metadata"
                      src={file + c.preview}
                      onError={() => PreviewError(true)}
                    />
                  )}
                </details>
              )}
              <small>
                Space to play · I / O to mark in and out · ← / → to step one
                second
              </small>
              <button onClick={() => action("save")}>Save edits</button>
              <button className="go" disabled={!cuts.some(x=>x.keep)} onClick={() => action("export","clips")}>
                Export clips
              </button>
              <button disabled={!cuts.some(x=>x.keep)} onClick={() => action("export")}>Export accepted cuts + chronological video</button>
              <details>
                <summary>HUD calibration · drag a box on the frame</summary>
                <button
                  onClick={() => {
                    if (confirm("Replace current cuts with a fresh analysis?"))
                      action("reanalyze");
                  }}
                >
                  Reanalyze with current settings
                </button>
                <select value={region} onChange={(e) => R(e.target.value)}>
                  <option>feed</option>
                  <option>face</option>
                </select>
                <div
                  style={{ position: "relative", touchAction: "none" }}
                  onPointerDown={(e) => (drag.current = point(e))}
                  onPointerUp={(e) => {
                    if (!drag.current) return;
                    let [a, b] = drag.current,
                      [x, y] = point(e);
                    drag.current = null;
                    if (Math.abs(x - a) > 0.02 && Math.abs(y - b) > 0.02)
                      set(region, [
                        Math.min(x, a),
                        Math.min(y, b),
                        Math.abs(x - a),
                        Math.abs(y - b),
                      ]);
                  }}
                >
                  <img
                    draggable={false}
                    width="100%"
                    src={file + "Analysis/frame.jpg"}
                  />
                  <div
                    style={{
                      position: "absolute",
                      border: "2px solid orange",
                      left: o[region][0] * 100 + "%",
                      top: o[region][1] * 100 + "%",
                      width: o[region][2] * 100 + "%",
                      height: o[region][3] * 100 + "%",
                    }}
                  />
                </div>
                Saved for new imports. Reanalyze to update this project.
              </details>
              </>}
            </section>
          )}
          {page === "settings" && (
            <>
          <section className="settings-intro">
            <h2>Quality and workflow</h2>
            <p>
              Highest available resolution and frame rate. Landscape exports keep the source dimensions.
              Shorts and Reels match the source short edge. Other cuts get lightweight vertical previews.
            </p>
            <div className="grid">
              {field("auto", "Automatically export after analysis")}
            </div>
          </section>
          <details open>
            <summary>Analysis & AI models</summary>
            <div className="grid">
              {field("profile", "Performance", [
                "Fast",
                "Balanced",
                "Maximum accuracy",
                "Background",
                "Low VRAM",
                "CPU only",
              ])}
              {field("model", "Whisper", [
                "off",
                "tiny",
                "base",
                "small",
                "large-v3",
                "turbo",
              ])}
              {field("track", "Analysis audio track (0 first)")}
              {o.model!=="turbo"&&o.model!=="off"&&field("translate", "English SRT · separate pass")}
              {field("chat", "Request replay chat")}
              {field("full", "Full conversation")}
              {field("ocr", "Experimental feed OCR")}
              {field("names", "Player aliases")}
              {field("prompt", "Vocabulary")}
              {field("triggers", "Triggers")}
              {field("dictionary", "Corrections a=b,c=d")}
              {field("weights", "Signal weights")}
              {field("llm", "Local Ollama suggestions")}
            </div>
          </details>
          <details>
            <summary>Shorts & long video settings</summary>
            <div className="grid">
              {field("hook", "Opening preview")}
              {field("autoFace", "Find webcam on import")}
              {field("length", "Clip seconds")}
              {field("limit", "Shorts · 0 all")}
              {field("minutes", "Long video minutes")}
              {field("layout", "Vertical layout", [
                "Blur",
                "Full HUD",
                "Center",
                "Face top",
                "Floating",
              ])}
              {field("burn", "Burn captions")}
              {field("script", "Subtitle script", [
                "Original",
                "Roman Telugu",
                "Roman Hindi",
                "Roman mixed",
              ])}
              {field("case", "Letter case", ["Original", "Upper", "Lower"])}
              {field("color", "Active word #RRGGBB")}
              {field("margin", "Bottom margin %")}
              {field("muteWords", "Mask caption terms")}
              {field("font", "Caption font")}
              {field("size", "Caption size")}
            </div>
          </details>
            </>
          )}
        </article>
      </main>
    </>
  );
}
createRoot(document.querySelector("#root")).render(<Studio />);
