import { useCallback, useEffect, useRef, useState } from "react";
import { Any, call, rupees } from "./api";
import { Approve, Changes, Price } from "./Agree";
import { Brief } from "./Brief";
import { Chat } from "./Chat";
import { Proposals } from "./Market";
import { Points } from "./Points";
import { Preview } from "./Preview";
import { Questions } from "./Questions";
import { A, go as open, Icon, Logo, useSession } from "./ui";

export function Project({ address, guest }: { address: string; guest?: boolean }) {
  const { user } = useSession();
  const [data, setData] = useState<Any>(null);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [tab, setTab] = useState(location.pathname.split("/")[3] || "");
  const [talk, setTalk] = useState(0); // counts up when “Answer by talking” is pressed
  const busy = useRef(0);

  const load = useCallback(async () => {
    if (busy.current || document.hidden) return;
    try {
      const fresh = await call("/project/" + address);
      if (!busy.current) setData(fresh);
    } catch (e: any) {
      setData((old: Any) => { if (!old) setError(e.message); return old; });
    }
  }, [address]);

  useEffect(() => { // the review guide opens one page of a project, such as /w/id/brief
    const moved = () => setTab(location.pathname.split("/")[3] || "");
    addEventListener("popstate", moved);
    return () => removeEventListener("popstate", moved);
  }, []);

  useEffect(() => {
    load();
    const timer = setInterval(load, 7000); // shows what the other person has changed
    document.addEventListener("visibilitychange", load);
    return () => { clearInterval(timer); document.removeEventListener("visibilitychange", load); };
  }, [load]);

  const act = useCallback(async (action: string, body: object = {}) => {
    busy.current++;
    try {
      const fresh = await call("/project/" + address, { action, ...body });
      if (!fresh.deleted) setData(fresh);
      setNote("");
      return fresh;
    } catch (e: any) {
      setNote(e.message);
      return null;
    } finally {
      busy.current--;
    }
  }, [address]);

  if (error) return <main className="center"><h1>We could not open this project</h1><p>{error}</p><A href="/">Go to the start page</A></main>;
  if (!data) return <main className="center"><p>Opening the project</p></main>;

  const freelancer = data.role === "freelancer";
  const tabs = [
    ...(data.can_label ? [["points", "Message"]] : []),
    ...(data.screens.length ? [["preview", freelancer ? "Preview" : "Try your project"]] : []),
    ["questions", "Questions"], ["brief", "Brief"], ["price", "Price"], ["approve", "Approve"], ["changes", "Changes"],
    ["chat", "Chat"],
  ];
  const choosing = !guest && data.owner === "client" && !data.hired && !freelancer;
  if (choosing) tabs.splice(tabs.findIndex(([id]) => id === "price"), 3, ["proposals", "Proposals"]);
  const keep = async () => { try { open("/w/" + (await call("/join", { key: address })).id); } catch (e: any) { setNote(e.message); } };
  const current = tabs.some(([id]) => id === tab) ? tab : tabs[0][0];
  const go = (id: string) => { setTab(id); window.scrollTo(0, 0); };
  const { brief } = data;

  return (
    <div className={"project" + (guest ? " guest" : "")}>
      <header className="top">
        {guest ? <A href="/" className="brand"><Logo /></A> : null}
        <div className="who"><b>{data.title}</b><span>{freelancer ? "Freelancer view" : "Client view"}</span></div>
        {guest && user && user.role === data.role && <button onClick={keep}>Add to my projects</button>}
        <div className="meters" aria-live="polite">
          <div><b className={brief.guess === 1 ? "good" : ""}>{brief.guess.toLocaleString("en-IN")}</b><span>possible project{brief.guess > 1 ? "s" : ""}</span></div>
          {data.quote > 0 ? <div><b>{rupees(data.quote + brief.extra)}</b><span>quotation</span></div> : <div><b>{brief.low === brief.high ? rupees(brief.low) : `${rupees(brief.low)} to ${rupees(brief.high)}`}</b><span>{brief.low === brief.high ? "estimated price" : "price range"}</span></div>}
        </div>
      </header>
      <nav className="tabs" aria-label="Project" ref={(nav: any) => { const on = nav?.querySelector("[aria-current]"); if (on && nav.dataset.on !== on.textContent) { nav.dataset.on = on.textContent; nav.scrollLeft = on.offsetLeft - nav.offsetLeft - 16; } }}>
        {tabs.map(([id, name]) => <button key={id} className={"tab-" + id} aria-current={current === id ? "page" : undefined} onClick={() => go(id)}>{id === "chat" && <Icon name="chat" />}{name}</button>)}
      </nav>
      {!data.saved && <p className="warn">This copy of BriefBox has no permanent storage yet. Projects may disappear.</p>}
      {note && <p className="error" role="alert">{note} <button className="link" onClick={() => setNote("")}>Close</button></p>}
      <div className={"work" + (current === "chat" ? " chatting" : "")}>
      <main className="page">
        {current === "points" && <Points data={data} act={act} go={go} />}
        {current === "preview" && <Preview data={data} act={act} go={go} />}
        {current === "questions" && <Questions data={data} act={act} go={go} talk={() => { setTalk(talk + 1); if (innerWidth <= 1180) go("chat"); }} />}
        {current === "brief" && <Brief data={data} act={act} go={go} />}
        {current === "price" && <Price data={data} act={act} go={go} />}
        {current === "approve" && <Approve data={data} act={act} go={go} />}
        {current === "changes" && <Changes data={data} act={act} go={go} />}
        {current === "proposals" && <Proposals data={data} refresh={load} />}
      </main>
      <Chat data={data} act={act} address={address} shown={current === "chat"} begin={talk} />
      </div>
    </div>
  );
}
