import React, {useState} from "react";

const drills = {
  "Crosshair placement": "Pause before contact. Predict head height and mark how often your first correction is vertical across ten duels.",
  "Moving shot": "Practice 20 Deagle peeks on a practice server. Stop before firing once. Check movement inaccuracy with the practice HUD if available.",
  "AWP re-peek": "After each shot, identify cover and a second angle. Count unsupported repeat peeks over your next five AWP rounds.",
  "Trading": "Review the entry from both POVs if available. On five entries, check whether the second player can see the same fight in time.",
  "Utility": "Pick one contested choke. Rehearse a flash with a teammate five times and check that they swing as it pops.",
  "Clutch decision": "Pause before the first fight. List the clock, bomb, last known positions and escape routes. Choose a way to isolate one opponent."
};
const hooks = {
  "Decision": "Freeze just before the choice. Ask “Hold or swing?” then show the outcome.",
  "Reaction": "Lead with the original Telugu or Hindi reaction. Add one short English translation and show what triggered it.",
  "Lesson": "Show the mistake, replay the decision slowly, then explain one change for next time."
};
const storageKey = "zany.journal.v1";
export default function Journal({job, player, seek, clip, mode="all"}) {
  const [rows, setRows] = useState<any[]>(()=>JSON.parse(localStorage.getItem(storageKey) || "[]"));
  const [topic, choose] = useState(Object.keys(drills)[0]);
  const [hook, pick] = useState("Decision");
  const [platform, select] = useState("Shorts");
  const [error, warn] = useState("");
  function save(next) {
    try {
      localStorage.setItem(storageKey, JSON.stringify(next));
      setRows(next);
      warn("");
      return true;
    } catch {
      warn("Browser storage failed. Changes were not saved.");
      return false;
    }
  }
  const recent = rows.filter(r=>r.topic).slice(0,20);
  const counts = Object.keys(drills).map(name=>({name,n:recent.filter(r=>r.topic===name).length}))
    .sort((a,b)=>b.n-a.n);
  const posts = rows.filter(r=>r.platform===platform);
  function replay(t) {
    player.current.pause();
    seek(Math.max(0,t-5));
    player.current.scrollIntoView({block:"center"});
  }
  function entry(r) {
    return <div key={r.id}>
      <button onClick={()=>replay(r.time)}>↶ {r.time}s · −5s</button>
      {r.topic || r.platform+" · "+r.hook+" · "+r.views+" views · "+r.watch+"s avg"} · {r.note}
      <button onClick={()=>{if(confirm("Remove this entry?")) save(rows.filter(x=>x.id!==r.id))}}>Remove</button>
    </div>;
  }
  return <>
    {error && <p className="warn">{error}</p>}
    <details hidden={mode==="clips"} open={mode==="review"}>
      <summary>CS2 review · {rows.filter(r=>r.job===job && r.topic).length} moments</summary>
      <p>Pause at a mistake. Check what you knew before the fight. Include won rounds too.</p>
      <form onSubmit={e=>{
        e.preventDefault();
        const note = e.currentTarget.elements.namedItem("note") as HTMLInputElement;
        if(save([{id:crypto.randomUUID(),job,time:Math.floor(player.current.currentTime),topic,note:note.value},...rows])) note.value="";
      }}>
        <select aria-label="Review focus" value={topic} onChange={e=>choose(e.target.value)}>
          {Object.keys(drills).map(k=><option key={k}>{k}</option>)}
        </select>
        <p>{drills[topic]}</p>
        <input name="note" required aria-label="Round note" placeholder="Mirage CT, R8 · Re-peeked mid alone. Next time fall back to ticket."/>
        <button>Log at playhead</button>
      </form>
      {recent.length>0 && <>
        <h3>Last {recent.length} notes across all matches</h3>
        {counts.filter(c=>c.n).map(c=><div key={c.name}>{c.name} · {c.n}</div>)}
        {counts[0].n>counts[1].n && counts[0].n>=2 && <p>Next practice · {drills[counts[0].name]}</p>}
      </>}
      {rows.filter(r=>r.job===job && r.topic).map(entry)}
    </details>
    <details hidden={mode==="review"}>
      <summary>Clip growth · compare openings</summary>
      <select aria-label="Platform" value={platform} onChange={e=>select(e.target.value)}>
        {["Shorts","Reels","TikTok"].map(k=><option key={k}>{k}</option>)}
      </select>
      <select aria-label="Opening" value={hook} onChange={e=>pick(e.target.value)}>
        {Object.keys(hooks).map(k=><option key={k}>{k}</option>)}
      </select>
      <p>{hooks[hook]}</p>
      <p>Enter each post once at 48 hours. Compare similar lengths on the same platform. Use attributed follows or subscribers only.</p>
      {clip && <form key={JSON.stringify([job,clip.start,platform,hook])} onSubmit={e=>{
        e.preventDefault();
        const f=new FormData(e.currentTarget);
        if(save([{job,id:crypto.randomUUID(),time:clip.start,platform,hook,note:f.get("note"),views:Number(f.get("views")),watch:Number(f.get("watch")),fans:f.get("fans")},...rows])) e.currentTarget.reset();
      }}>
        <input name="note" required placeholder="Post title and final length" aria-label="Post title and final length"/>
        <label>Views<input required type="number" name="views" min="1"/></label>
        <label>Average watch time in seconds<input required type="number" name="watch" min="0" step="any"/></label>
        <label>New followers or subscribers (optional)<input type="number" name="fans" min="0"/></label>
        <button>Log {platform} result at {clip.start}s</button>
      </form>}
      <h3>{platform} · all projects</h3>
      {!posts.length && <p>No results yet.</p>}
      {Object.keys(hooks).map(k=>{
        const group=posts.filter(r=>r.hook===k);
        if(!group.length) return null;
        const tracked=group.filter(r=>r.fans!=="");
        const sum=(list,key)=>list.reduce((s,r)=>s+Number(r[key]),0);
        return <p key={k}>{k} · {group.length} posts · {(sum(group,"watch")/group.length).toFixed(1)}s mean watch time per post
          {tracked.length>0 && " · "+(1000*sum(tracked,"fans")/sum(tracked,"views")).toFixed(2)+" follows per 1,000 views ("+tracked.length+" tracked)"}</p>;
      })}
      {posts.filter(r=>r.job===job).map(entry)}
    </details>
    <small>Journal saved in this browser only · <a style={{color:"#ff9955"}} download="zany-journal.json" href={"data:application/json;charset=utf-8,"+encodeURIComponent(JSON.stringify(rows,null,2))}>Download all entries</a></small>
  </>;
}
