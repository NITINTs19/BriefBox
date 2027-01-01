import { useEffect, useRef, useState } from "react";
import { canListen, canSpeak, Ear, LANGUAGES, listen, MAX_WORDS, quiet, speak } from "../../ai_nitin/voice/speech";
import { Any, call } from "./api";
import { Icon, Problem } from "./ui";

// "Save it" said aloud counts as pressing the button. A plain "yes" does not, because it can be an answer.
const saysSave = (t: string) => t.trim().split(/\s+/).length <= 6 && /\bsave\b|सेव|சேவ்/i.test(t) && !/\b(no|not|don'?t|mat|nahi|vendam)\b|मत|नहीं|வேண்டாம்/i.test(t);
const STATE: Any = { listening: "Listening", thinking: "Thinking", speaking: "Speaking" };

/** Messages between the client, the freelancer and the assistant. The person chooses to type or to talk. */
export function Chat({ data, act, address, shown }: Any) {
  const [list, setList] = useState<Any[]>([]);
  const [text, setText] = useState("");
  const [toAi, setToAi] = useState(true);
  const [language, setLanguage] = useState("en-IN");
  const [dictating, setDictating] = useState(false); // one spoken message, checked before sending
  const [talking, setTalking] = useState(false); // a conversation: it asks, listens, answers aloud and listens again
  const [state, setState] = useState("");
  const [spoken, setSpoken] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const last = useRef(0), ear = useRef<Ear | null>(null), talk = useRef(false), box = useRef<HTMLDivElement>(null), input = useRef<HTMLTextAreaElement>(null);
  const now = useRef<Any>({}); // the newest values, for steps that finish later
  now.current = { list, toAi, language, data };
  const alone = data.owner === "client" && !data.hired;
  const other = data.role === "client" ? "Freelancer" : "Client";

  const add = (more: Any[]) => {
    const fresh = more.filter((m) => m.seq > last.current);
    if (!fresh.length) return;
    last.current = Math.max(...fresh.map((m) => m.seq));
    setList((old) => [...old, ...fresh.filter((m) => !old.some((o) => o.seq === m.seq))]);
  };
  const load = () => call(`/chat/${address}?after=${last.current}`).then((d) => add(d.messages), () => {});
  const end = () => { talk.current = false; setTalking(false); setState(""); ear.current?.cancel(); quiet(); setText(""); };
  useEffect(() => {
    load();
    const timer = setInterval(() => { if (!document.hidden) load(); }, 5000);
    return () => { clearInterval(timer); talk.current = false; ear.current?.cancel(); quiet(); };
  }, [address]);
  useEffect(() => { box.current?.scrollTo({ top: box.current.scrollHeight }); }, [list.length, busy, talking, shown]);

  const isSaved = (s: Any) => now.current.data.decisions.find((d: Any) => d.id === s.decision)?.answer?.option === s.option;
  const save = (s: Any) => act("answer", { decision: s.decision, option: s.option });

  async function post(body: object) {
    setBusy(true); setError("");
    try {
      const sent = await call("/chat/" + address, { language: now.current.language, ...body });
      add(sent.messages);
      return sent.messages;
    } catch (e: any) { setError(e.message); return null; } finally { setBusy(false); }
  }
  async function send() {
    if (!text.trim()) return;
    ear.current?.cancel(); setDictating(false);
    if (await post({ text, ai: toAi, via: spoken ? "voice" : "text" })) { setText(""); setSpoken(false); }
  }

  // ---- talking
  const say = (words: string) => { setState("speaking"); speak(words, () => talk.current && hear(), now.current.language); };
  function hear() {
    setText(""); setState("listening");
    ear.current = listen({ language: now.current.language, words: setText, pause: 3500, patience: 45000, done: answer });
  }
  async function answer(words: string, problem: string) {
    if (!talk.current) return;
    if (!words) { end(); return setError(problem); }
    setState("thinking");
    if (saysSave(words)) for (const s of now.current.list.flatMap((m: Any) => m.suggestions || [])) if (!isSaved(s)) await save(s);
    let sent = await post({ text: words, ai: now.current.toAi, via: "voice" });
    if (!sent && talk.current) { await new Promise((r) => setTimeout(r, 1500)); sent = await post({ text: words, ai: now.current.toAi, via: "voice" }); } // one more try after a short break
    if (!talk.current) return;
    if (!sent) { end(); return setText(words); }
    say(sent.find((m: Any) => m.by === "ai")?.text || "Sent.");
  }
  async function startTalk() {
    ear.current?.cancel(); setDictating(false); setError(""); setText("");
    talk.current = true; setTalking(true); setState("thinking");
    const asked = [...list].reverse().find((m) => m.by === "ai");
    if (!toAi) return hear();
    if (asked && (language !== "hi-IN" || /[\u0900-\u097F]/.test(asked.text))) return say(asked.text); // the assistant speaks first
    const sent = await post({ ask: true });
    if (!talk.current) return;
    sent ? say(sent[0].text) : end();
  }
  const startType = () => { end(); setTimeout(() => input.current?.focus()); };

  // ---- one spoken message
  function dictate() {
    if (dictating) return ear.current?.finish();
    setError(""); quiet(); setDictating(true);
    const before = text ? text + " " : "";
    ear.current = listen({ language, words: (t) => setText(before + t), done: (t, problem) => { setDictating(false); if (problem) setError(problem); if (t) { setText(before + t); setSpoken(true); } } });
  }

  const who = (m: Any) => m.by === data.role ? "You" : m.by === "ai" ? "BriefBox AI" : m.name || other;
  const fresh = data.role === "client" && list.length > 0 && !list.some((m) => m.by === "client");
  const voices = <select value={language} onChange={(e) => setLanguage(e.target.value)} disabled={talking || dictating} aria-label="Language you speak in">{LANGUAGES.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select>;

  return (
    <section className="chat" aria-label="Chat">
      <div className="chat-head"><h2>Chat</h2>
        {canListen && canSpeak && <div className="switch" role="group" aria-label="How you want to answer"><button aria-pressed={!talking} onClick={startType}>Type</button><button aria-pressed={talking} onClick={() => !talking && startTalk()}><Icon name="mic" />Talk</button></div>}</div>
      <div className="chat-list" ref={box} aria-live="polite">
        {!list.length && <div className="chat-empty"><p><b>Ask about this project, or write to your client.</b></p></div>}
        {list.map((m) => (
          <article key={m.seq} className={"say " + (m.by === data.role ? "mine" : m.by)}>
            <span className="small">{who(m)}{m.to === "ai" ? " to the assistant" : ""}{m.via === "voice" ? ", spoken" : ""}</span>
            <p>{m.text}</p>
            {m.suggestions?.map((s: Any) => <button key={s.decision} className={"suggest" + (isSaved(s) ? " saved" : "")} disabled={isSaved(s)} onClick={() => save(s)}><span>{s.short}</span><b>{s.label}</b><i>{isSaved(s) ? "Saved" : "Save this answer"}</i></button>)}
            {m.by !== data.role && canSpeak && !talking && <button className="link hear" onClick={() => speak(m.text, undefined, language)}><Icon name="sound" />Read aloud</button>}
          </article>))}
        {fresh && !talking && <div className="choose"><p><b>How would you like to answer?</b> You can change this at any time.</p>
          <div className="row"><button onClick={startType}>Type my answers</button>{canListen && canSpeak ? <button onClick={startTalk}><Icon name="mic" />Talk to the assistant</button> : <span className="small">To talk, open BriefBox in Chrome, Edge or Safari.</span>}{canListen && canSpeak && voices}</div></div>}
        {busy && toAi && !talking && <p className="small">The assistant is reading.</p>}
      </div>
      {talking ? (
        <div className={"talk " + state}>
          <p className="talk-state"><i aria-hidden="true" />{STATE[state]}</p>
          <p className="talk-words">{text || (state === "listening" ? "Take your time. Short pauses are fine." : "")}</p>
          <div className="row">
            {state === "listening" && <button className="main" disabled={!text} onClick={() => ear.current?.finish()}>I’m done speaking</button>}
            {state === "speaking" && <button onClick={() => { quiet(); hear(); }}>Skip and answer</button>}
            <button onClick={startType}>Stop talking</button>
          </div>
          <p className="small">Say “save it” to save the suggested answers. Your browser turns speech into text, and may use its own online service.</p>
        </div>
      ) : (
        <form className="chat-write" onSubmit={(e) => { e.preventDefault(); send(); }}>
          <Problem text={error} />
          <div className="chat-to" role="group" aria-label="Send to">
            <button type="button" aria-pressed={toAi} onClick={() => setToAi(true)}>Assistant</button>
            <button type="button" aria-pressed={!toAi} disabled={alone} onClick={() => setToAi(false)} title={alone ? "Choose a freelancer first" : ""}>{other}</button>
            {canListen && voices}
          </div>
          <div className="chat-line">
            {canListen && <button type="button" className={"mic" + (dictating ? " on" : "")} onClick={dictate} aria-label={dictating ? "Finish speaking" : "Speak a message"}><Icon name="mic" /></button>}
            <textarea ref={input} rows={2} maxLength={MAX_WORDS + 100} value={text} onChange={(e) => { setText(e.target.value); setSpoken(false); }} readOnly={dictating} aria-label="Message" placeholder={dictating ? "Listening. Speak now" : toAi ? "Type your answer or a question" : `Write to the ${other.toLowerCase()}`}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); if (!busy) send(); } }} />
            <button className="main" disabled={busy || !text.trim()} aria-label="Send"><Icon name="send" /></button>
          </div>
          <p className="small">{dictating ? "Short pauses are fine. Press the microphone when you finish, then check the text and send it." : data.hired || data.owner !== "client" ? "Both of you can read this chat, including questions to the assistant." : "A freelancer you choose will be able to read this chat."}</p>
        </form>
      )}
    </section>
  );
}
