import { useEffect, useRef, useState } from "react";
import { canRecord, agreed, hush, play, record, remembered, wake } from "../../ai_nitin/voice/ear";
import { Bars, canTalk, Language, Permission } from "../../ai_nitin/voice/Mic";
import { canListen, canSpeak, Ear, listen, MAX_WORDS, quiet, speak } from "../../ai_nitin/voice/speech";
import { Any, call } from "./api";
import { Icon, Problem } from "./ui";

// "Save it" counts as pressing the button. A plain "yes" does not, because it can be an answer.
const saysSave = (t: string) => t.trim().split(/\s+/).length <= 6 && /\bsave\b|சேவ்|சேமி|सेव/i.test(t) && !/\b(no|not|don'?t|mat|nahi|vendam|venam)\b|मत|नहीं|வேண்டாம்|வேணாம்/i.test(t);
const STATE: Any = { listening: "Listening", writing: "Understanding you", thinking: "Thinking", speaking: "Speaking" };

/** Messages between the client, the freelancer and the assistant. The person chooses to type, to tap an option or to talk. */
export function Chat({ data, act, address, shown, begin }: Any) {
  const [list, setList] = useState<Any[]>([]);
  const [text, setText] = useState("");
  const [toAi, setToAi] = useState(true);
  const [language, setLanguage] = useState(remembered);
  const [dictating, setDictating] = useState(""); // one spoken message, checked before sending
  const [talking, setTalking] = useState(false); // a conversation: it asks, listens, answers aloud and listens again
  const [state, setState] = useState("");
  const [loud, setLoud] = useState(0);
  const [asking, setAsking] = useState(""); // waiting for permission to use the microphone: "talk" or "mic"
  const [reading, setReading] = useState(0);
  const [spoken, setSpoken] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const last = useRef(0), ear = useRef<Ear | null>(null), talk = useRef(false), missed = useRef(0), backup = useRef(!canRecord), box = useRef<HTMLDivElement>(null), input = useRef<HTMLTextAreaElement>(null);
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
  const load = () => call(`/chat/${address}?after=${last.current}`).then((d) => { if (!d.ai) backup.current = true; add(d.messages); }, () => {});
  const silence = () => { hush(); quiet(); setReading(0); };
  const end = () => { talk.current = false; setTalking(false); setState(""); ear.current?.cancel(); silence(); setText(""); };
  useEffect(() => {
    load();
    const timer = setInterval(() => { if (!document.hidden) load(); }, 5000);
    return () => { clearInterval(timer); talk.current = false; ear.current?.cancel(); hush(); quiet(); };
  }, [address]);
  useEffect(() => { box.current?.scrollTo({ top: box.current.scrollHeight }); }, [list.length, busy, talking, shown, asking]);
  useEffect(() => { if (begin) startTalk(); }, [begin]);

  const isSaved = (s: Any) => now.current.data.decisions.find((d: Any) => d.id === s.decision)?.answer?.option === s.option;
  const save = (s: Any) => act("answer", { decision: s.decision, option: s.option });
  /** The newest suggestion for each decision that is still open. */
  const unsaved = () => {
    const newest: Any = {};
    for (const s of now.current.list.flatMap((m: Any) => m.suggestions || [])) newest[s.decision] = s;
    return Object.values(newest).filter((s: Any) => !now.current.data.decisions.find((d: Any) => d.id === s.decision)?.answer) as Any[];
  };
  const saveAll = async () => { for (const s of unsaved()) await save(s); };

  async function post(body: object) {
    setBusy(true); setError("");
    try {
      const sent = await call("/chat/" + address, { language: now.current.language, ...body });
      add(sent.messages);
      return sent.messages;
    } catch (e: any) { setError(e.message); return null; } finally { setBusy(false); }
  }
  async function send() {
    const words = text;
    if (!words.trim()) return;
    ear.current?.cancel(); setDictating("");
    if (toAi && saysSave(words)) await saveAll();
    if (await post({ text: words, ai: toAi, via: spoken ? "voice" : "text" })) { setText(""); setSpoken(false); }
  }
  async function choose(d: Any, o: Any) { // a tap is a clear decision, so it is saved at once
    silence();
    if (await act("answer", o ? { decision: d.id, option: o.id } : { decision: d.id, later: true })) await post({ text: o ? o.label : `I will decide this later: ${d.short}`, ai: true });
  }
  function change(l: string) { // ask the same question again in the new language
    setLanguage(l); now.current.language = l;
    const asked = [...list].reverse().find((m) => m.by === "ai");
    if (toAi && asked?.ask && (asked.language || "en-IN") !== l) { silence(); post({ ask: true }); }
  }

  // ---- hearing and reading aloud. The AI voice comes first. The browser's own voice is the backup.
  function hear(options: Any) {
    const own = () => listen({ language: now.current.language, ...options, pause: options.pause + 1700 });
    if (backup.current) { if (canListen) return own(); options.done("", "Voice is not available right now. Please type instead."); return null; }
    return record({
      ...options, level: setLoud, write: async (sound: string) => (await call("/hear", { sound, language: now.current.language, key: address })).text,
      done: (words: string, problem: string, busyNow?: boolean) => {
        if (busyNow && canListen) { backup.current = true; setError("The AI voice is busy. Your browser is listening now. Please say it again."); setTimeout(() => { backup.current = !canRecord; }, 90_000); ear.current = own(); options.again?.(); return; }
        options.done(words, problem);
      },
    });
  }
  async function readAloud(m: Any, started: () => void, done: () => void) {
    if (!backup.current) { const ok = await play(address, m.seq, started); if (ok === null) return; if (ok) return done(); }
    started();
    speak(canSpeak && /[\u0B80-\u0BFF\u0900-\u097F]/.test(m.text) ? m.speech || m.text : m.text, done);
  }

  // ---- talking
  const say = (m: Any) => { setState("thinking"); readAloud(m, () => talk.current && setState("speaking"), () => talk.current && turn()); };
  function turn() {
    setText(""); setState("listening");
    ear.current = hear({ words: setText, pause: 1700, patience: 45000, writing: () => setState("writing"), again: () => setState("listening"), done: answer });
  }
  async function answer(words: string, problem: string) {
    if (!talk.current) return;
    if (!words) {
      if (/^Nothing was heard/.test(problem) && ++missed.current < 3) { setError("I did not hear that clearly. Please say it again, a little closer to the microphone."); return turn(); }
      end(); return setError(problem);
    }
    missed.current = 0; setError(""); setText(words); setState("thinking");
    if (saysSave(words)) await saveAll();
    const body = { text: words, ai: now.current.toAi, via: "voice" };
    let sent = await post(body);
    if (!sent && talk.current) { await new Promise((r) => setTimeout(r, 1500)); sent = await post(body); } // one more try after a short break
    if (!talk.current) return;
    if (!sent) { end(); return setText(words); }
    const reply = sent.find((m: Any) => m.by === "ai");
    reply ? say(reply) : turn();
  }
  async function startTalk() {
    if (talk.current) return;
    if (canRecord && !agreed()) return setAsking("talk");
    wake(); setAsking(""); ear.current?.cancel(); silence(); setDictating(""); setError(""); setText("");
    talk.current = true; missed.current = 0; setTalking(true); setState("thinking");
    if (!toAi) return turn();
    const asked = [...now.current.list].reverse().find((m: Any) => m.by === "ai");
    if (asked && (asked.language || "en-IN") === now.current.language) return say(asked); // the assistant speaks first
    const sent = await post({ ask: true });
    if (!talk.current) return;
    sent ? say(sent[0]) : end();
  }
  const startType = () => { end(); setAsking(""); setTimeout(() => input.current?.focus()); };

  // ---- one spoken message
  function dictate() {
    if (dictating) return ear.current?.finish();
    if (canRecord && !agreed()) return setAsking("mic");
    wake(); setAsking(""); setError(""); silence(); setDictating("listening");
    const before = text ? text + " " : "";
    ear.current = hear({ words: (t: string) => setText(before + t), pause: 4500, writing: () => setDictating("writing"), again: () => setDictating("listening"), done: (t: string, problem: string) => { setDictating(""); setError(problem); if (t) { setText(before + t); setSpoken(true); } } });
  }

  const who = (m: Any) => m.by === data.role ? "You" : m.by === "ai" ? "BriefBox AI" : m.name || other;
  const fresh = data.role === "client" && list.length > 0 && !list.some((m) => m.by === "client");
  const newest = list[list.length - 1];
  const open = newest?.by === "ai" && !busy ? data.decisions.find((d: Any) => d.id === newest.ask && d.state === "open" && !d.answer) : null;
  const ready = unsaved();
  const picker = <Language value={language} set={change} off={talking || !!dictating || busy} />;

  return (
    <section className="chat" aria-label="Chat">
      <div className="chat-head"><h2>Chat</h2>
        {canTalk && <div className="switch" role="group" aria-label="How you want to answer"><button aria-pressed={!talking} onClick={startType}>Type</button><button aria-pressed={talking} onClick={() => !talking && startTalk()}><Icon name="mic" />Talk</button></div>}</div>
      <div className="chat-list" ref={box} aria-live="polite">
        {!list.length && <div className="chat-empty"><p><b>Ask about this project, or write to your client.</b></p></div>}
        {list.map((m) => (
          <article key={m.seq} className={"say " + (m.by === data.role ? "mine" : m.by)}>
            <span className="small">{who(m)}{m.to === "ai" ? " to the assistant" : ""}{m.via === "voice" ? ", spoken" : ""}</span>
            <p>{m.text}</p>
            {m.suggestions?.map((s: Any) => <button key={s.decision} className={"suggest" + (isSaved(s) ? " saved" : "")} disabled={isSaved(s)} onClick={() => save(s)}><span>{s.short}</span><b>{s.label}</b><i>{isSaved(s) ? "Saved" : "Save this answer"}</i></button>)}
            {m.by !== data.role && (canSpeak || canRecord) && !talking && <button className="link hear" onClick={() => { if (reading === m.seq) return silence(); silence(); wake(); setReading(m.seq); readAloud(m, () => {}, () => setReading(0)); }}><Icon name="sound" />{reading === m.seq ? "Stop" : "Read aloud"}</button>}
          </article>))}
        {open && !asking && <div className="options" role="group" aria-label={open.question}>{open.options.map((o: Any) => <button key={o.id} disabled={talking && state === "writing"} onClick={() => { const on = talk.current; if (on) end(); choose(open, o).then(() => { if (on) startTalk(); }); }}>{o.label}</button>)}<button className="link" onClick={() => choose(open, null)}>Decide later</button></div>}
        {fresh && !talking && !asking && <div className="choose"><p><b>How would you like to answer?</b> Tap an option, type, or talk. You can change this at any time.</p>
          <div className="row"><button onClick={startType}>Type my answers</button>{canTalk ? <button onClick={startTalk}><Icon name="mic" />Talk to the assistant</button> : <span className="small">To talk, open BriefBox in Chrome, Edge or Safari.</span>}{picker}</div></div>}
        {asking && <Permission yes={() => asking === "talk" ? startTalk() : dictate()} no={startType} />}
        {busy && toAi && !talking && <p className="small">The assistant is reading.</p>}
      </div>
      {ready.length > 1 && <button className="save-all" onClick={saveAll}>Save all {ready.length} answers</button>}
      {talking ? (
        <div className={"talk " + state}>
          <p className="talk-state">{state === "listening" ? <Bars loud={loud} /> : <i aria-hidden="true" />}{STATE[state]}</p>
          <Problem text={error} />
          <p className="talk-words">{text || (state === "listening" ? "Speak naturally. You can mix languages." : "")}</p>
          <div className="row">
            {state === "listening" && <button className="main" onClick={() => ear.current?.finish()}>I’m done speaking</button>}
            {state === "speaking" && <button onClick={() => { silence(); turn(); }}>Skip and answer</button>}
            <button onClick={startType}>Stop talking</button>
          </div>
          <p className="small">Say “save it” to save the suggested answers. The sound goes to Google’s AI to become text. BriefBox does not keep it.</p>
        </div>
      ) : (
        <form className="chat-write" onSubmit={(e) => { e.preventDefault(); send(); }}>
          <Problem text={error} />
          <div className="chat-to" role="group" aria-label="Send to">
            <button type="button" aria-pressed={toAi} onClick={() => setToAi(true)}>Assistant</button>
            <button type="button" aria-pressed={!toAi} disabled={alone} onClick={() => setToAi(false)} title={alone ? "Choose a freelancer first" : ""}>{other}</button>
            {picker}
          </div>
          <div className="chat-line">
            {canTalk && <button type="button" className={"mic" + (dictating ? " on" : "")} disabled={dictating === "writing"} onClick={dictate} aria-label={dictating ? "Finish speaking" : "Speak a message"}><Icon name="mic" /></button>}
            <textarea ref={input} rows={2} maxLength={MAX_WORDS + 100} value={text} onChange={(e) => { setText(e.target.value); setSpoken(false); }} readOnly={!!dictating} aria-label="Message" placeholder={dictating === "writing" ? "Writing your words" : dictating ? "Listening. Speak now" : toAi ? "Type in any language" : `Write to the ${other.toLowerCase()}`}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); if (!busy) send(); } }} />
            <button className="main" disabled={busy || !!dictating || !text.trim()} aria-label="Send"><Icon name="send" /></button>
          </div>
          {dictating ? <p className="small dictating"><Bars loud={loud} /> Short pauses are fine. Press the microphone when you finish, then check the text and send it.</p>
            : <p className="small">{data.hired || data.owner !== "client" ? "Both of you can read this chat, including questions to the assistant." : "A freelancer you choose will be able to read this chat."}</p>}
        </form>
      )}
    </section>
  );
}
