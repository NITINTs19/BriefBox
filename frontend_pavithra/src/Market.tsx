import { useState } from "react";
import { Any, call, rupees } from "./api";
import { A, go, initials, Problem, useData, useForm, useSession } from "./ui";

export const range = (p: Any) => p.low === p.high ? rupees(p.low) : `${rupees(p.low)} to ${rupees(p.high)}`;
const ago = (ms: number) => { const h = Math.floor((Date.now() - ms) / 3600000); return h < 1 ? "just now" : h < 24 ? `${h} hour${h > 1 ? "s" : ""} ago` : `${Math.floor(h / 24)} day${h > 47 ? "s" : ""} ago`; };

/** A client writes a new project. A freelancer adds a message that a client sent. */
export function Post() {
  const client = useSession().user.role === "client";
  const [title, setTitle] = useState("");
  const [text, setText] = useState("");
  const { busy, error, submit } = useForm(async () => { const made = await call("/post", { title, text }); go("/w/" + made.id); });
  return (
    <main className="board slim">
      <h1>{client ? "Post a project" : "Add a client’s request"}</h1>
      <p className="lead">{client ? "Write it the way you would in a chat. Next, you will see what is clear and decide what is missing. Nothing is public until you open it for proposals." : "Paste the message you received. You will get a brief, and a link your client can open without an account."}</p>
      <form onSubmit={submit}>
        <label>Project name<input id="title" maxLength={90} required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Online clothing store" /></label>
        <label>{client ? "What do you need?" : "The client’s message"}<textarea id="text" rows={8} required minLength={5} maxLength={5000} value={text} onChange={(e) => setText(e.target.value)} placeholder="I want to build an online clothing store. Customers should pay with UPI…" /></label>
        <p className="small">Leave out phone numbers, addresses and other private details.</p>
        <Problem text={error} />
        <button className="main" disabled={busy}>{busy ? "Reading it" : "Read my message"}</button>
      </form>
    </main>
  );
}

export function Jobs() {
  const { data, error } = useData("/jobs");
  const [find, setFind] = useState("");
  const shown = (data || []).filter((j: Any) => (j.title + j.text + j.type).toLowerCase().includes(find.toLowerCase()));
  return (
    <main className="board">
      <div className="board-head"><h1>Find work</h1><input id="find" className="find" type="search" value={find} onChange={(e) => setFind(e.target.value)} placeholder="Search projects" aria-label="Search projects" /></div>
      <Problem text={error} />
      {data && !shown.length && <div className="empty"><h2>{find ? "No project matches this search" : "No open projects right now"}</h2><p>{find ? "Try a shorter word." : "New projects appear here as soon as a client opens one. You can also add a request you received."}</p>{!find && <A className="button" href="/post">Add a request</A>}</div>}
      <ul className="jobs">{shown.map((j: Any) => (
        <li key={j.id}><A href={"/jobs/" + j.id}>
          <div><h2>{j.title}</h2><p className="small">{j.client}, {ago(j.at)}. {j.proposals} proposal{j.proposals === 1 ? "" : "s"}{j.mine ? ". You sent one" : ""}</p><p>{j.text.slice(0, 200)}</p></div>
          <div className="num"><b>{range(j)}</b><span>price range</span></div>
          <div className={"num open-points" + (j.open.length ? "" : " none")}><b>{j.open.length}</b><span>open point{j.open.length === 1 ? "" : "s"}</span></div>
        </A></li>))}</ul>
    </main>
  );
}

export function Job({ id }: { id: string }) {
  const { data: j, error, setData } = useData("/jobs/" + id);
  if (!j) return <main className="board"><Problem text={error} />{error && <A href="/jobs">See other projects</A>}</main>;
  return (
    <main className="board job">
      <div>
        <A href="/jobs">All open projects</A>
        <h1>{j.title}</h1><p className="small">{j.client}, {ago(j.at)}. {j.type}</p>
        <blockquote>{j.text}</blockquote>
        {j.open.length > 0 && <div className="gap"><h2>Still open</h2><p>Nobody has decided these yet. They are why the price is a range.</p><ul>{j.open.map((o: string) => <li key={o}>{o}</li>)}</ul></div>}
        {j.sections.map((s: Any) => <section key={s.name}><h2>{s.name}</h2><ul>{s.lines.map((l: string) => <li key={l}>{l}</li>)}</ul></section>)}
      </div>
      <Proposal key={j.proposal?.status || "new"} j={j} done={setData} />
    </main>
  );
}

function Proposal({ j, done }: Any) {
  const old = j.proposal;
  const [price, setPrice] = useState(String(old?.price || ""));
  const [minimum, setMinimum] = useState(String(old?.minimum || ""));
  const [days, setDays] = useState(String(old?.days || ""));
  const [note, setNote] = useState(old?.note || "");
  const { busy, error, submit } = useForm(async () => done(await call("/jobs/" + j.id, { price: Number(price), minimum: Number(minimum || 0), days: Number(days), note })));
  return (
    <form className="panel offer" onSubmit={submit}>
      <h2>{old ? "Your proposal" : "Send a proposal"}</h2>
      <p>The estimate for this brief is <b>{range(j)}</b>, using sample prices.</p>
      <label>Your price (₹)<input id="price" type="number" min={1} required value={price} onChange={(e) => setPrice(e.target.value)} /></label>
      <label>Lowest price you accept (₹)<input id="minimum" type="number" min={0} value={minimum} onChange={(e) => setMinimum(e.target.value)} /><span className="small">Private. The client never sees it.</span></label>
      <label>Days you need<input id="days" type="number" min={1} max={365} required value={days} onChange={(e) => setDays(e.target.value)} /></label>
      <label>Message to the client<textarea id="note" rows={5} required maxLength={1000} value={note} onChange={(e) => setNote(e.target.value)} /></label>
      <Problem text={error} />
      <button className="main" disabled={busy}>{old ? "Update proposal" : "Send proposal"}</button>
      {old && <p className="small">Sent. You can change it until the client chooses.</p>}
    </form>
  );
}

const Skills = ({ list }: { list: string[] }) => list?.length ? <ul className="skills">{list.map((s) => <li key={s}>{s}</li>)}</ul> : null;

export function Person({ p }: { p: Any }) {
  return (
    <div className="person">
      <span className="face" aria-hidden="true">{initials(p.name)}</span>
      <div><h2>{p.name}</h2>{p.headline && <p>{p.headline}</p>}<Skills list={p.skills} />
        {p.about && <p className="small">{p.about}</p>}
        {p.works?.length > 0 && <details><summary>Earlier work</summary>{p.works.map((w: Any) => <div key={w.title} className="work"><b>{w.title}</b>{w.did && <p>{w.did}</p>}{w.link && <a href={w.link} target="_blank" rel="noreferrer noopener">Open</a>}</div>)}</details>}</div>
      {p.rate > 0 && <div className="num"><b>{rupees(p.rate)}</b><span>starting price</span></div>}
    </div>
  );
}

export function People() {
  const { data, error } = useData("/people");
  return (
    <main className="board"><h1>Freelancers</h1><p className="lead">To work with someone here, post a project and open it for proposals.</p><Problem text={error} />
      {data?.length === 0 && <div className="empty"><h2>No profiles yet</h2><p>Freelancers appear here when they fill in their profile.</p></div>}
      <ul className="people">{data?.map((p: Any) => <li key={p.id}><Person p={p} /></li>)}</ul></main>
  );
}

/** The client's side: open the project, compare proposals and choose one. */
export function Proposals({ data, refresh }: Any) {
  const { data: d, error, load } = useData("/proposals/" + data.id);
  const list = useForm(async () => { await call("/listing/" + data.id, { open: !d.open, title: data.title }); await load(); });
  const [chosen, setChosen] = useState("");
  const hire = useForm(async () => { await call("/hire/" + data.id, { proposal: chosen }); await refresh(); });
  if (!d) return <Problem text={error} />;
  const left = data.brief.open.length;
  return (
    <div className="narrow">
      <h1>Proposals</h1>
      <div className="settled listing"><div><b>{d.open ? "Open. Freelancers can see this project." : "Closed. Only you can see this project."}</b>
        <p>{left ? `${left} point${left > 1 ? "s are" : " is"} still open. Prices are closer when you decide them first.` : "Every point is decided, so freelancers price the same work."}</p></div>
        <button className={d.open ? "" : "main"} disabled={list.busy} onClick={list.submit}>{d.open ? "Close it" : "Open for proposals"}</button></div>
      <Problem text={list.error || hire.error} />
      {d.open && !d.proposals.length && <p>No proposals yet. They will appear here.</p>}
      {d.proposals.map((p: Any) => (
        <article key={p.id} className="proposal"><div className="proposal-top"><div className="num"><b>{rupees(p.price)}</b><span>price</span></div><div className="num"><b>{p.days}</b><span>day{p.days > 1 ? "s" : ""}</span></div></div>
          <p className="note">{p.note}</p><Person p={p.by} />
          {d.open && (chosen === p.id
            ? <div className="row"><span>{p.by.name} will join this project at {rupees(p.price)}. Others will see it as closed.</span><button className="main" disabled={hire.busy} onClick={hire.submit}>Yes, choose {p.by.name.split(" ")[0]}</button><button onClick={() => setChosen("")}>Cancel</button></div>
            : <button onClick={() => setChosen(p.id)}>Choose this proposal</button>)}
        </article>))}
    </div>
  );
}
