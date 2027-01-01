import { useEffect, useRef, useState } from "react";
import { call } from "../../frontend_pavithra/src/api";
import { Icon } from "../../frontend_pavithra/src/ui";
import { agree, agreed, canRecord, record, remember, remembered, wake } from "./ear";
import { canListen, Ear, LANGUAGES, listen } from "./speech";

type Any = any;
export const canTalk = canRecord || canListen;

/** Asked once, before the microphone is used for the first time. */
export function Permission({ yes, no }: Any) {
  return (
    <div className="choose" role="dialog" aria-label="Use your voice">
      <p><b>Use your voice?</b> BriefBox sends what you say to Google’s AI, only to change it into words. BriefBox does not save the sound. Please do not say phone numbers, passwords or card details.</p>
      <div className="row"><button className="main" autoFocus onClick={() => { agree(); wake(); yes(); }}>Allow and start</button><button onClick={no}>Type instead</button></div>
    </div>
  );
}

export function Bars({ loud }: { loud: number }) {
  return <span className="bars" aria-hidden="true">{[0.5, 0.8, 1, 0.8, 0.5].map((k, i) => <i key={i} style={{ height: 4 + loud * k * 22 + "px" }} />)}</span>;
}

export const Language = ({ value, set, off }: Any) => <select value={value} onChange={(e) => { remember(e.target.value); set(e.target.value); }} disabled={off} aria-label="Language">{LANGUAGES.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select>;

/** Speaking into a text box, for example when a client describes a new project. */
export function Dictate({ text, set }: Any) {
  const [language, setLanguage] = useState(remembered);
  const [state, setState] = useState("");
  const [loud, setLoud] = useState(0);
  const [problem, setProblem] = useState("");
  const ear = useRef<Ear | null>(null);
  useEffect(() => () => ear.current?.cancel(), []);
  if (!canTalk) return null;

  function start(backup = !canRecord) {
    setProblem(""); setState("listening"); wake();
    const before = text.trim() ? text.trim() + " " : "", put = (t: string) => set((before + t).slice(0, 5000));
    const done = (t: string, trouble: string, busy?: boolean) => { setState(""); if (t) put(t); else if (busy && canListen) start(true); else setProblem(trouble); };
    ear.current = backup ? listen({ language, words: put, done }) : record({ write: async (sound) => (await call("/hear", { sound, language })).text, words: put, done, level: setLoud, writing: () => setState("writing"), pause: 5000 });
  }
  if (state === "ask") return <Permission yes={() => start()} no={() => setState("")} />;
  return (
    <div className="dictate">
      <div className="row">
        <button type="button" className={state === "listening" ? "stop" : ""} disabled={state === "writing"} onClick={() => state === "listening" ? ear.current?.finish() : agreed() ? start() : setState("ask")}><Icon name="mic" />{state === "listening" ? "I’m done speaking" : state === "writing" ? "Writing your words" : "Say it instead"}</button>
        {state === "listening" ? <Bars loud={loud} /> : <Language value={language} set={setLanguage} off={!!state} />}
      </div>
      {problem && <p className="error">{problem}</p>}
    </div>
  );
}
