// The backup voice: the browser changes speech into text and reads text aloud. It is used when the AI voice (ear.ts) is off or busy.
type Any = any;
const Recognition = (window as Any).SpeechRecognition || (window as Any).webkitSpeechRecognition;
export const canListen = Boolean(Recognition);
export const canSpeak = "speechSynthesis" in window;
export const LANGUAGES = [["en-IN", "English"], ["ta-IN", "தமிழ் Tamil"], ["ta-Latn", "Tanglish"], ["hi-IN", "हिन्दी Hindi"], ["hi-Latn", "Hinglish"]];
const heardAs = (l: string) => l === "ta-Latn" ? "ta-IN" : l === "hi-Latn" ? "hi-IN" : l; // browsers do not know Tanglish or Hinglish
export const MAX_WORDS = 3900; // letters in one message. The server accepts 4,000.

export const BLOCKED = "The microphone is blocked. Allow it in your browser, or type instead.";
export const SILENT = "Nothing was heard. Try again, or type instead.";
const phone = /Android|iPhone|iPad/i.test(navigator.userAgent);

type Options = { language: string; words: (text: string) => void; done: (text: string, problem: string) => void; pause?: number; patience?: number };
export type Ear = { finish: () => void; cancel: () => void };

/** Listens until the person has really finished.
 *  A browser closes the microphone after any short pause. For English and Hindi we open it again and keep every word,
 *  until there is silence for `pause` milliseconds or the person presses a button. Tamil keeps its one-phrase setting, which works well. */
export function listen({ language, words, done, pause = 6000, patience = 30000 }: Options): Ear {
  const once = heardAs(language) === "ta-IN";
  let kept = "", live = "", over = false, timer: Any, mic: Any, failed = 0;
  const text = () => (kept + " " + live).replace(/\s+/g, " ").trim();
  const end = (tell: boolean, problem = "") => {
    if (over) return;
    over = true;
    clearTimeout(timer);
    const said = text();
    try { mic?.abort(); } catch { /* already closed */ }
    if (tell) done(said, said ? "" : problem || SILENT);
  };
  const wait = () => { clearTimeout(timer); timer = setTimeout(() => end(true), text() ? pause : patience); };
  const open = () => {
    if (over) return;
    const opened = Date.now();
    mic = new Recognition();
    mic.lang = heardAs(language);
    mic.interimResults = true;
    mic.continuous = !once && !phone; // phones repeat words in this mode, so there we only open it again
    mic.onresult = (e: Any) => {
      if (over) return;
      live = [...e.results].map((r: Any) => r[0].transcript).join(" ");
      failed = 0;
      words(text());
      if (!once) text().length > MAX_WORDS ? end(true) : wait();
    };
    mic.onerror = (e: Any) => {
      if (e.error === "not-allowed" || e.error === "service-not-allowed") end(true, BLOCKED);
      else if (e.error === "audio-capture") end(true, "No microphone was found. You can type instead.");
      else if (e.error === "network") end(true, "The browser’s speech service could not be reached. Check your internet, or type instead.");
    };
    mic.onend = () => {
      if (over) return;
      kept = text(); live = "";
      if (once) return end(true);
      if (Date.now() - opened < 400 && ++failed > 8) return end(true, "The microphone keeps closing. Close other apps that use it, or type instead.");
      setTimeout(open, 150);
    };
    try { mic.start(); } catch { if (++failed > 8) end(true, "The microphone is busy. Try again."); else setTimeout(open, 300); }
  };
  if (!once) wait();
  open();
  return { finish: () => end(true), cancel: () => end(false) };
}

let turn = 0;
let current: Any = null; // kept here on purpose: some browsers drop an utterance that nothing points to, and never say it ended

const pieces = (text: string) => (text.match(/[^.!?।\n]+[.!?।\n]*/g) || [text]).flatMap((s) => s.match(/.{1,160}(\s|$)|\S+/g) || [s]).map((s) => s.trim()).filter(Boolean);

/** Reads text aloud, then calls done. It always calls done, even if the browser forgets to say that it has finished. */
export function speak(text: string, done: () => void = () => {}) {
  if (!canSpeak) return done();
  const mine = ++turn;
  speechSynthesis.cancel();
  const lang = /[\u0B80-\u0BFF]/.test(text) ? "ta-IN" : /[\u0900-\u097F]/.test(text) ? "hi-IN" : "en-IN";
  const voice = speechSynthesis.getVoices?.().find((v) => v.lang.replace("_", "-") === lang);
  if (!voice && lang === "ta-IN") return done(); // an English voice cannot read Tamil letters. The text is on the screen.
  const list = pieces(text);
  const next = () => {
    if (mine !== turn) return;
    const piece = list.shift();
    if (!piece) return done();
    let moved = false;
    const began = Date.now(), least = 700 + piece.length * 50, most = 3000 + piece.length * 120;
    const move = () => { if (moved) return; moved = true; clearInterval(guard); next(); };
    // Go on if the browser went silent without telling us, or is stuck.
    const guard = setInterval(() => { const ms = Date.now() - began; if (ms > most || (ms > least && !speechSynthesis.speaking && !speechSynthesis.pending)) move(); }, 250);
    current = new SpeechSynthesisUtterance(piece);
    current.lang = lang;
    if (voice) current.voice = voice;
    current.onend = move;
    current.onerror = move;
    speechSynthesis.speak(current);
  };
  next();
}
export const quiet = () => { turn++; if (canSpeak) speechSynthesis.cancel(); };
