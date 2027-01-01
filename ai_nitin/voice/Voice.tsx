import { useEffect, useRef, useState } from "react";

type Any = any;
export const Recognition = (window as Any).SpeechRecognition || (window as Any).webkitSpeechRecognition;

/** Finds the option that shares the most words with what was said. A tie means we do not guess. */
export function closest(said: string, options: Any[]) {
  const text = " " + said.toLowerCase().replace(/[^\w\s]/g, " ").replace(/\s+/g, " ") + " ";
  const scores = options.map((o) => {
    const words = new Set<string>([...o.words, ...o.label.toLowerCase().split(/\W+/).filter((w: string) => w.length > 3)]);
    return [...words].filter((w) => text.includes(" " + w + " ")).length;
  });
  const best = Math.max(...scores);
  return best > 0 && scores.filter((s) => s === best).length === 1 ? options[scores.indexOf(best)] : null;
}

export function Voice({ questions, act, close }: Any) {
  const [agreed, setAgreed] = useState(false);
  const [language, setLanguage] = useState("en-IN");
  const [listening, setListening] = useState(false);
  const [said, setSaid] = useState("");
  const [problem, setProblem] = useState("");
  const mic = useRef<Any>(null);
  const d = questions[0];

  const stop = () => { mic.current?.abort(); speechSynthesis?.cancel(); setListening(false); };
  useEffect(() => stop, []);

  function listen() {
    setProblem("");
    const r = new Recognition();
    mic.current = r;
    r.lang = language;
    r.interimResults = true;
    r.onresult = (e: Any) => setSaid([...e.results].map((x: Any) => x[0].transcript).join(" "));
    r.onerror = (e: Any) => { if (e.error !== "aborted") setProblem(e.error === "not-allowed" ? "The microphone is blocked. Allow it in your browser, or type your answer below." : "We could not hear that. Try again, or type your answer below."); };
    r.onend = () => setListening(false);
    try { r.start(); setListening(true); } catch { setListening(false); }
  }

  function ask() {
    stop();
    setSaid("");
    if (!d) return;
    if (!("speechSynthesis" in window)) return listen();
    const speech = new SpeechSynthesisUtterance(`${d.question} ${d.options.map((o: Any) => o.label).join(", or, ")}?`);
    speech.lang = "en-IN";
    speech.onend = listen;
    speech.onerror = (e: Any) => { if (e.error !== "canceled" && e.error !== "interrupted") listen(); };
    speechSynthesis.speak(speech);
  }

  useEffect(() => { if (agreed && d) ask(); }, [agreed, d?.id]);

  if (!agreed) return (
    <div className="voice">
      <h2>Answer by talking</h2>
      <p>BriefBox reads each question aloud and listens for your answer. You see your words as text and can correct them before they are saved.</p>
      <p>BriefBox does not record or keep your voice. Your browser changes speech into text, and some browsers send the sound to their own service (for example, Google for Chrome) to do this.</p>
      <label>I will speak in
        <select value={language} onChange={(e) => setLanguage(e.target.value)}><option value="en-IN">English</option><option value="ta-IN">Tamil</option><option value="hi-IN">Hindi</option></select>
      </label>
      {language !== "en-IN" && <p className="small">Answers in this language are saved in your own words. The questions are read in English.</p>}
      <div className="row"><button className="main" onClick={() => setAgreed(true)}>I agree, start</button><button onClick={close}>Type instead</button></div>
    </div>
  );
  if (!d) return <div className="voice"><h2>That was the last question</h2><button className="main" onClick={close}>Close</button></div>;

  const match = said && !listening ? closest(said, d.options) : null;
  const save = (body: object) => { stop(); setSaid(""); act("answer", { decision: d.id, ...body }); };
  return (
    <div className="voice" aria-live="polite">
      <span className="small">{questions.length} left</span>
      <h2>{d.question}</h2>
      <p>{d.options.map((o: Any) => o.label).join(" · ")}</p>
      <label>{listening ? "Listening" : "Your answer"}<input value={said} maxLength={300} onChange={(e) => setSaid(e.target.value)} placeholder={listening ? "Speak now" : "Press “Ask again” or type here"} /></label>
      {problem && <p className="error">{problem}</p>}
      {said.trim() && !listening && (match
        ? <div className="row"><span>Did you mean <b>{match.label}</b>?</span><button className="main" onClick={() => save({ option: match.id })}>Yes, save</button><button onClick={() => save({ own: said })}>No, save my words</button></div>
        : <button className="main" onClick={() => save({ own: said })}>Save my words</button>)}
      <div className="row"><button onClick={ask}>Ask again</button><button onClick={() => save({ later: true })}>Answer later</button><button className="link" onClick={() => { stop(); close(); }}>Stop talking</button></div>
    </div>
  );
}
