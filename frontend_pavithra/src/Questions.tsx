import { useState } from "react";
import { canTalk } from "../../ai_nitin/voice/Mic";
import { Any } from "./api";
import { Decision } from "./Decision";

/** Words such as "premium" stay unclear until somebody explains them. */
function Unclear({ p, act }: Any) {
  const [text, setText] = useState("");
  const yesNo = ["feature", "deliverable", "limit"].includes(p.kind);
  return (
    <div className="gap">
      <span className="tag">{p.quote ? `Unclear: “${p.quote}”` : "Not in the message"}</span>
      <h3>{p.question || `Please explain: ${p.label}`}</h3>
      {yesNo ? <><button onClick={() => act("clarify", { id: p.id, yes: true })}>Yes, include it</button><button onClick={() => act("clarify", { id: p.id, yes: false })}>No, leave it out</button></> : (
        <form className="row" onSubmit={(e) => { e.preventDefault(); act("clarify", { id: p.id, text: p.kind === "deadline" ? new Date(text + "T00:00").toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" }) : text }); }}>
          <input type={p.kind === "deadline" ? "date" : "text"} maxLength={300} value={text} onChange={(e) => setText(e.target.value)} aria-label={p.label} />
          <button disabled={!text.trim()}>Save</button>
        </form>)}
    </div>
  );
}

export function Questions({ data, act, go, talk }: Any) {
  const active = data.decisions.filter((d: Any) => d.state !== "skipped");
  const unclear = data.points.filter((p: Any) => p.status === "unclear");
  if (!data.points.some((p: Any) => p.kind === "deadline")) unclear.push({ id: "x_date", kind: "deadline", label: "Deadline", quote: "", question: "On which date do you need it?" });
  const open = active.filter((d: Any) => d.state === "open" && !d.answer && !d.later);
  return (
    <div className="narrow">
      <h1>Questions</h1>
      <p>Choose, write, talk, or leave a question for later. The preview, brief and price range follow every answer.</p>
      {canTalk
        ? <p><button className="main" disabled={!open.length} onClick={talk}>Answer by talking</button> <span className="small">In English, Tamil, Hindi, or a mix.</span></p>
        : <p className="small">Voice answers work in Chrome, Edge and Safari. In this browser, please choose or type.</p>}
      {active.map((d: Any) => <Decision key={d.id} d={d} act={act} plain />)}
      {unclear.length > 0 && <h2>Words that can mean different things</h2>}
      {unclear.map((p: Any) => <Unclear key={p.id} p={p} act={act} />)}
      <button className="main" onClick={() => go("brief")}>Read the brief</button>
    </div>
  );
}
