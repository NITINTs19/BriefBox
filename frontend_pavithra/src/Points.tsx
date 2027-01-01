import { useState } from "react";
import { Any, copy } from "./api";
import { go as open } from "./ui";

export const NAMES: Any = { confirmed: "Confirmed", unclear: "Unclear", excluded: "Not included", context: "Already in place" };

function Marked({ text, points }: { text: string; points: Any[] }) {
  const out: Any[] = [];
  let at = 0;
  for (const p of [...points].filter((p) => p.quote).sort((a, b) => a.at - b.at || b.quote.length - a.quote.length)) {
    if (p.at < at) continue;
    out.push(text.slice(at, p.at), <mark key={p.id} className={p.status} title={`${NAMES[p.status]}: ${p.label}`}>{text.slice(p.at, p.at + p.quote.length)}</mark>);
    at = p.at + p.quote.length;
  }
  return <blockquote>{out}{text.slice(at)}</blockquote>;
}

export function Points({ data, act, go }: Any) {
  const [add, setAdd] = useState("");
  const [copied, setCopied] = useState(false);
  const missing = data.decisions.filter((d: Any) => d.state !== "skipped" && !d.answer);
  const link = `${location.origin}/c/${data.client_key}`;
  const change = async () => { if (confirm("The old client link will stop working. Continue?")) await act("new_link"); };
  const remove = async () => { if (confirm("Delete this project and everything in it? This cannot be undone.") && await act("delete")) open("/"); };

  return (
    <div className="two">
      <section>
        <h2>The client’s message</h2>
        <Marked text={data.text} points={data.points} />
        <p className="legend">{Object.keys(NAMES).map((s) => <mark key={s} className={s}>{NAMES[s]}</mark>)}</p>
        <label>Project type
          <select value={data.pack} onChange={(e) => confirm("Changing the type removes the answers given so far. Continue?") && act("type", { pack: e.target.value })}>
            {data.packs.map((p: Any) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        </label>
        {data.role === "client" ? <p><button className="main" onClick={() => go("preview")}>Try your project</button> <button className="link" onClick={remove}>Delete project</button></p> : data.owner === "client" ? null : <div className="share">
          <h3>Send this link to your client</h3>
          <p>They decide the missing points on their phone. You will see each answer here.</p>
          <input readOnly value={link} aria-label="Client link" onFocus={(e) => e.target.select()} />
          <div className="row">
            <button className="main" onClick={async () => { await copy(link); setCopied(true); setTimeout(() => setCopied(false), 2000); }}>{copied ? "Copied" : "Copy client link"}</button>
            <a className="button" target="_blank" rel="noreferrer" href={link}>Open as client</a>
          </div>
          <p className="small">Keep this page’s own address private. It is your freelancer link. <button className="link" onClick={change}>Replace client link</button> <button className="link" onClick={remove}>Delete project</button></p>
        </div>}
      </section>
      <section>
        <h2>What it says</h2>
        <p>Check each label. Your correction always wins. {data.used_ai ? "Read by our rules and by AI." : "Read by our rules only."}</p>
        {!data.points.length && <p>The message does not name anything we can label yet. Add a point below, or let the client answer the questions.</p>}
        <ul className="points">
          {data.points.map((p: Any) => (
            <li key={p.id}>
              <div><b>{p.label}</b><span className="small">{p.quote ? `“${p.quote}”` : p.answer ? "explained by client" : "added by you"}{p.by === "ai" ? ", found by AI" : ""}</span></div>
              <select className={p.status} aria-label={`Label for ${p.label}`} value={p.status} onChange={(e) => act("point", { id: p.id, status: e.target.value })}>
                {Object.keys(NAMES).map((s) => <option key={s} value={s}>{NAMES[s]}</option>)}
              </select>
              <button className="link" aria-label={`Remove ${p.label}`} onClick={() => act("point", { id: p.id, remove: true })}>Remove</button>
            </li>
          ))}
        </ul>
        <form className="row" onSubmit={async (e) => { e.preventDefault(); if (await act("point", { add })) setAdd(""); }}>
          <input value={add} maxLength={300} onChange={(e) => setAdd(e.target.value)} placeholder={data.role === "client" ? "Add something you need" : "Add something you both know"} aria-label="Add a point" />
          <button disabled={!add.trim()}>Add</button>
        </form>
        <h2>Missing decisions ({missing.length})</h2>
        {missing.length ? <ul className="missing">{missing.map((d: Any) => <li key={d.id}>{d.short}</li>)}</ul> : <p>Everything on our list has been decided.</p>}
        <button className="main" onClick={() => go(data.screens.length ? "preview" : "questions")}>{data.role === "client" ? "Decide these" : "See how the client decides these"}</button>
      </section>
    </div>
  );
}
