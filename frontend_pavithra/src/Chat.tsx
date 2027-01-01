import { useEffect, useRef, useState } from "react";
import { canListen, canSpeak, LANGUAGES, listen, quiet, speak } from "../../ai_nitin/voice/speech";
import { Any, call } from "./api";
import { Icon, Problem } from "./ui";

/** Messages between the client, the freelancer and the assistant. Everything can be typed or spoken. */
export function Chat({ data, act, address }: Any) {
  const [list, setList] = useState<Any[]>([]);
  const [text, setText] = useState("");
  const alone = data.owner === "client" && !data.hired;
  const [toAi, setToAi] = useState(true);
  const [language, setLanguage] = useState("en-IN");
  const [listening, setListening] = useState(false);
  const [talking, setTalking] = useState(false); // hands-free: listen, answer aloud, listen again
  const [spoken, setSpoken] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const last = useRef(0), stop = useRef<Any>(null), talk = useRef(false), box = useRef<HTMLDivElement>(null);
  const other = data.role === "client" ? "Freelancer" : "Client";

  const add = (more: Any[]) => {
    const fresh = more.filter((m) => m.seq > last.current);
    if (!fresh.length) return;
    last.current = Math.max(...fresh.map((m) => m.seq));
    setList((old) => [...old, ...fresh]);
  };
  const load = () => call(`/chat/${address}?after=${last.current}`).then((d) => add(d.messages), () => {});
  useEffect(() => {
    load();
    const timer = setInterval(() => { if (!document.hidden) load(); }, 5000);
    return () => { clearInterval(timer); talk.current = false; stop.current?.(); quiet(); };
  }, [address]);
  useEffect(() => { box.current?.scrollTo({ top: box.current.scrollHeight }); }, [list.length, busy]);

  async function send(words: string, voice: boolean) {
    if (!words.trim()) return;
    setBusy(true); setError("");
    try {
      const sent = await call("/chat/" + address, { text: words, ai: toAi, via: voice ? "voice" : "text" });
      setText(""); setSpoken(false);
      add(sent.messages);
      const answer = sent.messages.find((m: Any) => m.by === "ai");
      if (talk.current) speak(answer ? answer.text : "Sent.", () => talk.current && hear());
    } catch (e: any) { setError(e.message); setText(words); end(); }
    setBusy(false);
  }
  function hear() {
    setError(""); quiet(); setListening(true);
    stop.current = listen(language, setText, (words, problem) => {
      setListening(false);
      if (problem) setError(problem);
      if (talk.current) return words ? send(words, true) : end();
      setSpoken(Boolean(words));
    });
  }
  function end() { talk.current = false; setTalking(false); setListening(false); stop.current?.(); quiet(); }
  const mic = () => listening ? (stop.current?.(), setListening(false), setSpoken(Boolean(text))) : hear();
  const handsFree = () => { if (talking) return end(); talk.current = true; setTalking(true); hear(); };
  const who = (m: Any) => m.by === data.role ? "You" : m.by === "ai" ? "BriefBox AI" : m.name || other;

  return (
    <section className="chat" aria-label="Chat">
      <div className="chat-head"><h2>Chat</h2>{canListen && canSpeak && <button className={talking ? "main" : ""} onClick={handsFree} aria-pressed={talking}><Icon name="mic" />{talking ? "Stop talking" : "Talk"}</button>}</div>
      <div className="chat-list" ref={box} aria-live="polite">
        {!list.length && <div className="chat-empty"><p><b>Ask, or just tell it what you want.</b></p><p>“What is still open?” “I want UPI only.” The assistant suggests answers, and you press a button to save them.</p></div>}
        {list.map((m) => (
          <article key={m.seq} className={"say " + (m.by === data.role ? "mine" : m.by)}>
            <span className="small">{who(m)}{m.to === "ai" ? " to the assistant" : ""}{m.via === "voice" ? ", spoken" : ""}</span>
            <p>{m.text}</p>
            {m.suggestions?.map((s: Any) => {
              const saved = data.decisions.find((d: Any) => d.id === s.decision)?.answer?.option === s.option;
              return <button key={s.decision} className={"suggest" + (saved ? " saved" : "")} disabled={saved} onClick={() => act("answer", { decision: s.decision, option: s.option })}><span>{s.short}</span><b>{s.label}</b><i>{saved ? "Saved" : "Save this answer"}</i></button>;
            })}
            {m.by !== data.role && canSpeak && <button className="link hear" onClick={() => speak(m.text)}><Icon name="sound" />Read aloud</button>}
          </article>))}
        {busy && toAi && <p className="small">The assistant is reading.</p>}
      </div>
      <form className="chat-write" onSubmit={(e) => { e.preventDefault(); send(text, spoken); }}>
        <Problem text={error} />
        <div className="chat-to" role="group" aria-label="Send to">
          <button type="button" aria-pressed={toAi} onClick={() => setToAi(true)}>Assistant</button>
          <button type="button" aria-pressed={!toAi} disabled={alone} onClick={() => setToAi(false)} title={alone ? "Choose a freelancer first" : ""}>{other}</button>
          {canListen && <select value={language} onChange={(e) => setLanguage(e.target.value)} aria-label="Language you speak in">{LANGUAGES.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select>}
        </div>
        <div className="chat-line">
          {canListen && <button type="button" className={"mic" + (listening ? " on" : "")} onClick={mic} aria-label={listening ? "Stop listening" : "Speak"}><Icon name="mic" /></button>}
          <textarea rows={2} maxLength={1500} value={text} onChange={(e) => { setText(e.target.value); setSpoken(false); }} aria-label="Message" placeholder={listening ? "Listening. Speak now" : toAi ? "Ask the assistant" : `Write to the ${other.toLowerCase()}`}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); if (!busy) send(text, spoken); } }} />
          <button className="main" disabled={busy || !text.trim()} aria-label="Send"><Icon name="send" /></button>
        </div>
        <p className="small">{data.hired || data.owner !== "client" ? "Both of you can read this chat, including questions to the assistant." : "A freelancer you choose will be able to read this chat."}{canListen ? " Your browser turns speech into text, and may use its own online service." : " To speak, open BriefBox in Chrome, Edge or Safari."}</p>
      </form>
    </section>
  );
}
