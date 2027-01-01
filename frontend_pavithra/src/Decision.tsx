import { useState } from "react";
import { Any } from "./api";

/** What one choice looks like on the project screen. */
export function Shown({ show }: { show: Any }) {
  const lines: string[] = show.lines || [];
  if (show.kind === "fields") return <div>{lines.map((l) => <div key={l} className="s-field">{l}</div>)}</div>;
  if (show.kind === "button") return <div><div className="s-button">{lines[0]}</div>{lines.slice(1).map((l) => <p key={l}>{l}</p>)}</div>;
  if (show.kind === "message") return <div className="s-message"><b>{lines[0]}</b>{lines.slice(1).map((l) => <p key={l}>{l}</p>)}</div>;
  if (show.kind === "tiles") return <div className="s-tiles">{lines.map((l) => <span key={l}>{l}</span>)}</div>;
  if (show.kind === "days") return <p>Dates less than {show.block} day{show.block > 1 ? "s" : ""} away are blocked.</p>;
  return <div>{lines.map((l) => <p key={l}>{l}</p>)}</div>;
}

/** One decision. While nobody has decided it, it is shown as a gap. */
export function Decision({ d, act, plain }: { d: Any; act: Any; plain?: boolean }) {
  const [own, setOwn] = useState<string | null>(null);
  if (d.state === "skipped") return <div className="settled">{d.skip_text}</div>;
  if (d.state === "waiting") return <div className="settled">First decide “{d.waits_for}”. This question depends on it.</div>;

  if (d.answer) {
    const option = d.options.find((o: Any) => o.id === d.answer.option);
    return (
      <div className="settled">
        <button className="link right" onClick={() => act("answer", { decision: d.id, clear: true })} aria-label={`Change ${d.short}`}>Change</button>
        {plain && <p className="small">{d.question}</p>}
        {option ? (plain || !option.show.lines?.length && option.show.kind !== "days" ? <b>{option.label}</b> : <Shown show={option.show} />) : <p>In your words: <b>{d.answer.own}</b></p>}
        {d.answer.quote && <p className="small">Already in the message: “{d.answer.quote}”</p>}
      </div>
    );
  }
  return (
    <div className="gap">
      <span className="tag">{d.later ? "Left for later" : "Nobody has decided this"}</span>
      <h3>{d.question}</h3>
      <p className="small">{d.why}</p>
      {d.options.map((o: Any) => <button key={o.id} onClick={() => act("answer", { decision: d.id, option: o.id })}>{o.label}</button>)}
      {own === null ? (
        <div className="row"><button className="link" onClick={() => setOwn("")}>Something else</button>{!d.later && <button className="link" onClick={() => act("answer", { decision: d.id, later: true })}>Answer later</button>}</div>
      ) : (
        <form className="row" onSubmit={(e) => { e.preventDefault(); act("answer", { decision: d.id, own }); }}>
          <input autoFocus maxLength={300} value={own} onChange={(e) => setOwn(e.target.value)} aria-label="Your own answer" placeholder="Write it in your own words" />
          <button disabled={!own.trim()}>Save</button>
        </form>
      )}
    </div>
  );
}
