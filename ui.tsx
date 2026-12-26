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
  const [s, S] = state<any>({ jobs: [] }),
    [id, I] = state(""),
    [o, O] = state({ ...initial, ...JSON.parse(localStorage.prefs || "{}") }),
    [url, U] = state(""),
    [err, E] = state(""),
    [cuts, C] = state<any[]>([]),
    [index, X] = state(0),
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
    if (j) {
      setFallback("");
      O({ ...initial, ...j.options });
      C(j.clips);
      X(0);
    }
  }, [id, j?.state, j?.clips[0]?.preview]);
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
        I(await api("new", { source, options: o }));
        E("");
      }
      U("");
    } catch (e) {
      E(String(e));
    }
  }
  async function action(a) {
    try {
      await api("job/" + id + "/" + a, { clips: cuts, options: o });
      E(a === "save" ? "Saved" : "");
      S(await api("status"));
    } catch (e) {
      E(String(e));
    }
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
            {opts.map((x) => (
              <option key={x} value={x}>
                {x || "Original"}
              </option>
            ))}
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
      if (c && ["i", "o"].includes(e.key))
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
  return (
    <>
      <header>
        <strong>
          ◢ ZANY <span>AI CLIPPER</span>
        </strong>
        <small>
          {s.codec}　 CPU {s.cpu}%　 RAM {s.ram}%　 {s.free} GB free
        </small>
      </header>
      <main>
        <aside>
          <h4>VIDEO LIBRARY</h4>
          <button
            onClick={() => {
              I("");
              O({ ...initial, ...JSON.parse(localStorage.prefs || "{}") });
            }}
          >
            ＋ New project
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
          <small>ZANYISLIVE　 /　 CS2 STUDIO</small>
          <h1>{j?.name || "From stream to highlights."}</h1>
          {!j ? (
            <section
              onDrop={(e) => {
                e.preventDefault();
                submit([...e.dataTransfer.files]);
              }}
              onDragOver={(e) => e.preventDefault()}
            >
              <input
                placeholder="Paste an authorized YouTube URL or local path"
                value={url}
                onChange={(e) => U(e.target.value)}
              />
              <p>
                Dropping files starts processing immediately. Drop recordings
                here or choose files to start with the settings below
              </p>
              <input
                type="file"
                multiple
                accept=".mp4,.mov,.mkv,.webm"
                onChange={(e) => submit(Array.from(e.target.files))}
              />
              {field("auto", "ZANY Auto Mode")}
              <button
                className="go"
                disabled={!url.trim()}
                onClick={() => submit([url])}
              >
                Generate Highlights　 →
              </button>
            </section>
          ) : (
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
                {ready && j.clips.some((a) => a.preview) && (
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
              {["Working", "Paused"].includes(j.state) && (
                <button onClick={() => action("pause")}>
                  {j.state === "Paused" ? "Resume" : "Pause at checkpoint"}
                </button>
              )}
              {["Error", "Interrupted"].includes(j.state) && (
                <button onClick={() => action("retry")}>Retry</button>
              )}
            </>
          )}
          {err && <p className="warn">{err}</p>}
          {ready && (
            <section>
              <p>Source · {j.info.width} × {j.info.height} · {Number(j.info.fps.toFixed(3))} fps</p>
              {fallback === id && <p className="warn">Original playback unavailable. Showing a 15 fps preview. Exports still use the original.</p>}
              <video
                ref={v}
                controls
                src={fallback === id ? file + "Proxies/review.mp4" : "/original/" + id}
                onError={() => setFallback(id)}
                onLoadedMetadata={() => seek(c?.start || 0)}
              />
              <div>
                {cuts.map((a, i) => (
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
                    let start = Math.floor(v.current.currentTime);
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
                  ＋ Cut here
                </button>
              </div>
              <Journal key={id} job={id} player={v} seek={seek} clip={c} />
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
              {c?.preview && (
                <details>
                  <summary>Vertical preview</summary>
                  <video controls src={file + c.preview} />
                </details>
              )}
              <small>
                Space to play · I / O to mark in and out · ← / → to step one
                second
              </small>
              <button onClick={() => action("save")}>Save edits</button>
              <button className="go" onClick={() => action("export")}>
                Export accepted cuts
              </button>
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
            </section>
          )}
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
              <p>Highest available resolution · highest FPS at that resolution · source-size exports</p>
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
        </article>
      </main>
    </>
  );
}
createRoot(document.querySelector("#root")).render(<Studio />);
