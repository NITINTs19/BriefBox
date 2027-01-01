import { useState } from "react";
import { Any, copy, rupees } from "./api";

function Line({ line, act }: Any) {
  const [text, setText] = useState<string | null>(null);
  if (text !== null) return (
    <li><form className="row" onSubmit={async (e) => { e.preventDefault(); if (await act("edit", { line: line.id, text })) setText(null); }}>
      <input autoFocus value={text} maxLength={300} onChange={(e) => setText(e.target.value)} aria-label="Edit this line" /><button disabled={!text.trim()}>Save</button><button type="button" className="link" onClick={() => setText(null)}>Cancel</button>
    </form></li>
  );
  return <li><span>{line.text}</span> <span className="small">{line.source}{line.edited ? ", edited" : ""}</span> <button className="link no-print" aria-label={`Edit: ${line.text}`} onClick={() => setText(line.text)}>Edit</button></li>;
}

function Copy({ text, children }: Any) {
  const [done, setDone] = useState(false);
  return <button onClick={async () => { await copy(text); setDone(true); setTimeout(() => setDone(false), 2000); }}>{done ? "Copied" : children}</button>;
}

export function Brief({ data, act, go }: Any) {
  const { brief } = data;
  const [ticks, setTicks] = useState<Any>({});
  const message = "Hi, before we start I need a few answers:\n" + brief.questions.map((q: string, i: number) => `${i + 1}. ${q}`).join("\n");
  return (
    <div className="narrow brief">
      <div className="row spread"><h1>Project brief</h1>
        <div className="row no-print"><Copy text={data.copy}>Copy brief</Copy><button onClick={() => window.print()}>Print or save as PDF</button></div></div>
      <p>{brief.title}. <b>{brief.counts.confirmed}</b> confirmed, <b>{brief.counts.unclear}</b> unclear, <b>{brief.counts.missing}</b> missing, <b>{brief.counts.pending}</b> pending.</p>
      {brief.sections.map((s: Any) => <section key={s.name}><h2>{s.name}</h2><ul>{s.lines.map((l: Any) => <Line key={l.id} line={l} act={act} />)}</ul></section>)}
      <section><h2>Price</h2><p>{data.quote ? rupees(data.quote + brief.extra) : <b className="tbc">To be confirmed</b>}{brief.extra > 0 && ` (includes ${rupees(brief.extra)} for agreed changes)`}</p></section>
      {brief.open.length > 0 && <section><h2>To be confirmed</h2><ul>{brief.open.map((o: Any) => <li key={o.id}><b className="tbc">{o.text}</b> <span className="small">{o.why}</span></li>)}</ul></section>}
      <section><h2>Checklist</h2>
        {brief.checklist.length ? <ul className="checks">{brief.checklist.map((c: Any) => <li key={c.id}><label><input type="checkbox" checked={!!ticks[c.id]} onChange={(e) => setTicks({ ...ticks, [c.id]: e.target.checked })} />{c.text}</label></li>)}</ul> : <p>Confirmed work will appear here.</p>}
        <div className="no-print"><Copy text={brief.checklist.map((c: Any) => `[${ticks[c.id] ? "x" : " "}] ${c.text}`).join("\n")}>Copy checklist</Copy></div>
      </section>
      <section className="no-print"><h2>Questions for the client</h2>
        {brief.questions.length ? <><ol>{brief.questions.map((q: string) => <li key={q}>{q}</li>)}</ol>{brief.more_questions > 0 && <p className="small">{brief.more_questions} more will appear after these are answered.</p>}<Copy text={message}>Copy as a message</Copy></> : <p>Nothing left to ask.</p>}
      </section>
      <p className="no-print">{data.owner === "client" && !data.hired ? <button className="main" onClick={() => go("proposals")}>Go to proposals</button> : <button className="main" onClick={() => go("price")}>Go to the price</button>}</p>
    </div>
  );
}
