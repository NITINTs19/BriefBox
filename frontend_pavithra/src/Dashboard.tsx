import { useEffect, useState } from "react";
import { Any, call, rupees } from "./api";
import { A, go, Problem, useData, useForm, useSession } from "./ui";

const STAGES: Any = { draft: "Draft", open: "Open for proposals", agree: "Agreeing", approved: "Approved" };
const ORDER = Object.keys(STAGES);

export function Dashboard() {
  const { user } = useSession();
  const { data, error, load } = useData("/home");
  const [link, setLink] = useState("");
  const add = useForm(async () => { const made = await call("/join", { key: link.trim().split("/").pop() }); go("/w/" + made.id); });
  useEffect(() => { const timer = setInterval(() => !document.hidden && load(), 15000); return () => clearInterval(timer); }, []);
  const client = user.role === "client";
  return (
    <main className="board">
      <div className="board-head"><h1>My projects</h1><A className="button main" href={client ? "/post" : "/jobs"}>{client ? "Post a project" : "Find work"}</A></div>
      <Problem text={error} />
      {data?.projects.length === 0 && <div className="empty"><h2>{client ? "Start with one message" : "No projects yet"}</h2>
        <p>{client ? "Write what you need the way you would say it in a chat. BriefBox shows what is still missing." : "Send a proposal on an open project. When a client chooses you, it appears here."}</p>
        <A className="button" href={client ? "/post" : "/jobs"}>{client ? "Post a project" : "See open projects"}</A></div>}
      <ul className="projects">{data?.projects.map((p: Any) => (
        <li key={p.id}><A href={"/w/" + p.id}>
          <div><h2>{p.title}</h2><p>{p.other ? `With ${p.other}` : p.text}</p></div>
          <div className="stage-bar" role="img" aria-label={`Stage: ${STAGES[p.stage]}`}>{ORDER.map((s, i) => <i key={s} className={i <= ORDER.indexOf(p.stage) ? "on" : ""} />)}<span>{STAGES[p.stage]}</span></div>
          <div className="num"><b className={p.guess === 1 ? "good" : ""}>{p.guess.toLocaleString("en-IN")}</b><span>possible project{p.guess > 1 ? "s" : ""}</span></div>
          <div className="num"><b>{p.quote ? rupees(p.quote) : p.low === p.high ? rupees(p.low) : `${rupees(p.low)} to ${rupees(p.high)}`}</b><span>{p.quote ? "quotation" : "price range"}</span></div>
          <span className="next">{p.next}</span>
        </A></li>))}</ul>
      <form className="add-link" onSubmit={add.submit}><label htmlFor="link">Got a private BriefBox link? Add it to your projects.</label>
        <div className="row"><input id="link" value={link} onChange={(e) => setLink(e.target.value)} placeholder="Paste the link" /><button disabled={!link.trim() || add.busy}>Add project</button></div><Problem text={add.error} /></form>
    </main>
  );
}
