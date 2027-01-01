import { useState } from "react";
import { Any, rupees } from "./api";

function Amount({ label, value, set }: Any) {
  return <label>{label}<input type="number" inputMode="numeric" min={0} value={value} onChange={(e) => set(e.target.value)} /></label>;
}

function OptionPrices({ data, act }: Any) {
  const [base, setBase] = useState(String(data.base_price));
  const save = (name: string, value: string) => value !== "" && act("prices", { prices: { [name]: Number(value) } });
  return (
    <details><summary>Your price for each option</summary>
      <p className="small">The range is the total of these. They start as sample amounts, so change them to your own.</p>
      <label className="price-row">Basic work<input type="number" min={0} value={base} onChange={(e) => setBase(e.target.value)} onBlur={() => save("base", base)} /></label>
      {data.decisions.map((d: Any) => <fieldset key={d.id}><legend>{d.short}</legend>
        {d.options.map((o: Any) => <label key={o.id} className="price-row">{o.label}<input type="number" min={0} defaultValue={o.price} onBlur={(e) => Number(e.target.value) !== o.price && save(`${d.id}.${o.id}`, e.target.value)} /></label>)}
      </fieldset>)}
    </details>
  );
}

function FreelancerPrice({ data, act }: Any) {
  const [quote, setQuote] = useState(String(data.quote || data.brief.high));
  const [minimum, setMinimum] = useState(String(data.minimum || ""));
  const { ask } = data;
  return (
    <>
      <OptionPrices data={data} act={act} />
      {ask?.status === "waiting" && <div className="gap"><h2>Your client asks for {rupees(ask.less)} less</h2><p>The new price would be {rupees(ask.price)}. This is not below your minimum.</p>
        <div className="row"><button className="main" onClick={() => act("reply", { accept: true })}>Accept {rupees(ask.price)}</button><button onClick={() => act("reply", { accept: false })}>Decline</button></div></div>}
      {ask?.status === "too_low" && <p className="settled">Your client asked for {rupees(ask.price)}, which is below your minimum. They were shown features they could leave out. Your minimum was not shown.</p>}
      <form className="panel" onSubmit={(e) => { e.preventDefault(); act("quote", { quote: Number(quote), minimum: Number(minimum || 0) }); }}>
        <h2>Your quotation</h2>
        <Amount label="Quotation (₹)" value={quote} set={setQuote} />
        <Amount label="Lowest price you accept (₹). Only you can see this." value={minimum} set={setMinimum} />
        <button className="main">{data.quote ? "Update quotation" : "Send quotation"}</button>
        {data.quote > 0 && <p>Current quotation: <b>{rupees(data.quote)}</b></p>}
      </form>
    </>
  );
}

function ClientPrice({ data, act, go }: Any) {
  const [less, setLess] = useState("");
  const { ask, quote } = data;
  if (!quote) return <p className="settled">Your freelancer has not sent a quotation yet. The range above gets smaller as you decide more points.</p>;
  return (
    <>
      <p className="big">{rupees(quote)}</p><p>Quotation from your freelancer</p>
      {ask?.status === "waiting" && <p className="settled">You asked for {rupees(ask.price)}. Waiting for your freelancer.</p>}
      {ask?.status === "accepted" && <p className="settled">Your freelancer accepted your request. The price is now {rupees(quote)}.</p>}
      {ask?.status === "declined" && <p className="settled">Your freelancer could not accept that price. The quotation stays {rupees(quote)}.</p>}
      {ask?.status === "too_low" && <div className="gap"><h2>{rupees(ask.price)} is not possible for the same work</h2>
        {ask.ideas.length ? <><p>You can choose something simpler. Your freelancer will then update the quotation.</p>
          {ask.ideas.map((i: Any) => <button key={i.decision} onClick={() => act("answer", { decision: i.decision, option: i.option })}>{i.short}: change to “{i.label}”, about {rupees(i.saves)} less</button>)}</> : <p>Try a smaller reduction.</p>}</div>}
      {ask?.status !== "waiting" && <form className="panel" onSubmit={async (e) => { e.preventDefault(); if (await act("ask", { less: Number(less) })) setLess(""); }}>
        <h2>Ask for a lower price</h2><Amount label="How much less (₹)" value={less} set={setLess} />
        {Number(less) > 0 && Number(less) < quote && <p>The new price would be {rupees(quote - Number(less))}.</p>}
        <button disabled={!(Number(less) > 0)}>Send request</button></form>}
      <button className="main" onClick={() => go("approve")}>Go to approval</button>
    </>
  );
}

export function Price({ data, act, go }: Any) {
  const { low, high } = data.brief;
  return (
    <div className="narrow">
      <h1>Price</h1>
      <p>{low === high ? <>With these choices, the estimate is <b>{rupees(low)}</b>.</> : <>With the choices made so far, the price can be from <b>{rupees(low)}</b> to <b>{rupees(high)}</b>.</>}</p>
      {data.role === "freelancer" ? <FreelancerPrice data={data} act={act} /> : <ClientPrice data={data} act={act} go={go} />}
    </div>
  );
}

export function Approve({ data, act, go }: Any) {
  const { approved, brief, quote, role } = data;
  const other = role === "client" ? "freelancer" : "client";
  const both = approved.client && approved.freelancer;
  return (
    <div className="narrow">
      <h1>Approve</h1>
      {!quote && <p className="settled">A quotation is needed before anyone can approve.</p>}
      {brief.open.length > 0 && <p className="settled"><b>{brief.open.length} points are still open.</b> They will be saved as “To be confirmed”. <button className="link" onClick={() => go("brief")}>Read the brief</button></p>}
      <ul className="signs">{["client", "freelancer"].map((who) => <li key={who} className={approved[who] ? "yes" : ""}><b>{who === role ? "You" : who === "client" ? "Client" : "Freelancer"}</b> {approved[who] ? "Approved" : "Not approved yet"}</li>)}</ul>
      {quote > 0 && !approved[role] && <button className="main" onClick={() => act("approve", { fingerprint: brief.fingerprint })}>Approve this brief and {rupees(quote + brief.extra)}</button>}
      {approved[role] && !both && <p>Waiting for the {other}. If anything changes, both of you approve again.</p>}
      {both && <p className="settled">You both approved the same version. Later requests go under <button className="link" onClick={() => go("changes")}>Changes</button>.</p>}
      {data.versions.length > 0 && <><h2>Saved versions</h2>
        <p className={data.intact ? "" : "error"}>{data.intact ? "No saved version has been edited after approval." : "Warning: a saved version does not match its seal. It was edited after approval."}</p>
        {[...data.versions].reverse().map((v: Any) => <details key={v.number}><summary>Version {v.number}, {new Date(v.at).toLocaleString("en-IN")}</summary><pre>{v.text}</pre><p className="small">Seal: {v.seal.slice(0, 16)}</p></details>)}
        <p className="small">The seal shows if a saved version was edited. It is not a legal signature.</p></>}
      <h2>History</h2>
      <ul className="history">{[...data.log].reverse().map((l: Any, i: number) => <li key={i}><span className="small">{new Date(l.at).toLocaleString("en-IN")}, {l.by}</span><br />{l.text}</li>)}</ul>
    </div>
  );
}

function Offer({ c, act }: Any) {
  const [type, setType] = useState(c.type === "unsure" ? "" : c.type);
  const [price, setPrice] = useState("0");
  const [days, setDays] = useState("0");
  return (
    <form className="panel" onSubmit={(e) => { e.preventDefault(); act("offer", { id: c.id, type, price: Number(price || 0), days: Number(days || 0) }); }}>
      <label>This change is<select value={type} onChange={(e) => setType(e.target.value)}><option value="">Choose</option><option value="minor">Minor, inside the agreed work</option><option value="major">Major, extra work</option></select></label>
      <div className="row"><Amount label="Extra price (₹)" value={price} set={setPrice} /><Amount label="Extra days" value={days} set={setDays} /></div>
      <div className="row"><button className="main" disabled={!type}>Send to client</button><button type="button" onClick={() => act("offer", { id: c.id, decline: true })}>Decline</button></div>
    </form>
  );
}

const STATE: Any = { new: "Waiting for the freelancer", offered: "Waiting for the client", agreed: "Agreed by both", declined: "Not going ahead" };

export function Changes({ data, act }: Any) {
  const [text, setText] = useState("");
  const client = data.role === "client";
  const started = data.versions.length > 0;
  return (
    <div className="narrow">
      <h1>Changes</h1>
      {!started && <p className="settled">Changes start after both of you approve the first version. Until then, simply change the answers.</p>}
      {started && client && <form className="panel" onSubmit={async (e) => { e.preventDefault(); if (await act("change", { text })) setText(""); }}>
        <label>What would you like to change?<textarea rows={3} maxLength={500} value={text} onChange={(e) => setText(e.target.value)} placeholder="For example: move the menu to the bottom" /></label>
        <button className="main" disabled={!text.trim()}>Check and send</button></form>}
      {started && !data.changes.length && <p>No changes have been requested.</p>}
      {[...data.changes].reverse().map((c: Any) => (
        <article key={c.id} className="change">
          <p className="small">{STATE[c.status]}</p><h2>{c.text}</h2>
          <p><b className={"kind " + c.type}>{c.type === "minor" ? "Minor" : c.type === "major" ? "Major" : "Needs a person"}</b> {c.why}</p>
          {c.note && <div className="settled"><p>{c.note.text}</p><p>Other ways to do it:</p><ul>{c.note.options.map((o: string) => <li key={o}>{o}</li>)}</ul></div>}
          {c.status === "new" && !client && <Offer c={c} act={act} />}
          {(c.status === "offered" || c.status === "agreed") && <p>{c.price ? `${rupees(c.price)} extra` : "No extra price"}, {c.days ? `${c.days} more day${c.days > 1 ? "s" : ""}` : "no extra time"}.</p>}
          {c.status === "offered" && client && <div className="row"><button className="main" onClick={() => act("agree", { id: c.id })}>Agree</button><button onClick={() => act("agree", { id: c.id, decline: true })}>Do not go ahead</button></div>}
        </article>
      ))}
    </div>
  );
}
