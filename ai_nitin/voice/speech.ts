// Speech for the chat. The browser changes speech into text and reads text aloud. BriefBox does not record sound.
type Any = any;
const Recognition = (window as Any).SpeechRecognition || (window as Any).webkitSpeechRecognition;
export const canListen = Boolean(Recognition);
export const canSpeak = "speechSynthesis" in window;
export const LANGUAGES = [["en-IN", "English"], ["ta-IN", "Tamil"], ["hi-IN", "Hindi"]];

/** Listens once. Gives the words while they are spoken, then calls done with the final text. Returns a function that stops it. */
export function listen(language: string, words: (text: string) => void, done: (text: string, problem: string) => void) {
  const mic = new Recognition();
  let text = "", problem = "", stopped = false;
  mic.lang = language;
  mic.interimResults = true;
  mic.onresult = (e: Any) => { text = [...e.results].map((r: Any) => r[0].transcript).join(" ").trim(); words(text); };
  mic.onerror = (e: Any) => {
    if (e.error === "aborted") return;
    problem = e.error === "not-allowed" ? "The microphone is blocked. Allow it in your browser, or type instead." : "Nothing was heard. Press the microphone to try again, or type.";
  };
  mic.onend = () => { if (!stopped) done(text, text ? "" : problem); };
  try { mic.start(); } catch { problem = "The microphone is busy. Try again."; setTimeout(() => done("", problem)); }
  return () => { stopped = true; mic.abort(); };
}

export function speak(text: string, done: () => void = () => {}) {
  if (!canSpeak) return done();
  speechSynthesis.cancel();
  const voice = new SpeechSynthesisUtterance(text);
  voice.lang = "en-IN";
  voice.onend = done;
  voice.onerror = (e: Any) => { if (e.error !== "canceled" && e.error !== "interrupted") done(); };
  speechSynthesis.speak(voice);
}
export const quiet = () => { if (canSpeak) speechSynthesis.cancel(); };
