// The AI voice. It records what the person says, finds the pauses, and sends the sound to be written down.
// Because the AI hears the sound itself, one sentence can mix Tamil, Hindi and English. The sound is never saved.
import { BLOCKED, Ear, SILENT } from "./speech";

type Any = any;
const Context = window.AudioContext || (window as Any).webkitAudioContext;
export const canRecord = Boolean(Context && (window as Any).MediaRecorder && navigator.mediaDevices?.getUserMedia);

let context: AudioContext | null = null;
/** Must be called from a click the first time, because phones only allow sound after a touch. */
export function wake() { if (!Context) return null; context ||= new Context(); if (context.state === "suspended") context.resume(); return context; }

const RATE = 16000, PART = 45_000, LONGEST_PART = 70_000, LONGEST = 300_000;

/** Any recording becomes a small WAV, because every phone records in a different format. */
async function toWav(sound: Blob): Promise<string> {
  const heard = await wake()!.decodeAudioData(await sound.arrayBuffer());
  const offline = new OfflineAudioContext(1, Math.max(1, Math.ceil(heard.duration * RATE)), RATE);
  const source = offline.createBufferSource();
  source.buffer = heard; source.connect(offline.destination); source.start();
  const samples = (await offline.startRendering()).getChannelData(0);
  const view = new DataView(new ArrayBuffer(44 + samples.length * 2));
  const word = (at: number, text: string) => [...text].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)));
  word(0, "RIFF"); view.setUint32(4, 36 + samples.length * 2, true); word(8, "WAVEfmt "); view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
  view.setUint32(24, RATE, true); view.setUint32(28, RATE * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true); word(36, "data"); view.setUint32(40, samples.length * 2, true);
  samples.forEach((s, i) => view.setInt16(44 + i * 2, Math.max(-1, Math.min(1, s)) * 32767, true));
  return new Promise((done, fail) => { const r = new FileReader(); r.onload = () => done(String(r.result).split(",")[1]); r.onerror = fail; r.readAsDataURL(new Blob([view])); });
}

type Options = {
  write: (sound: string) => Promise<string>; // sends a recording and returns the words
  words: (text: string) => void;             // the words so far
  done: (text: string, problem: string, busy?: boolean) => void;
  level?: (loud: number) => void;            // 0 to 1, for the moving bars
  writing?: () => void;                      // the person has finished and the words are being written
  pause?: number; patience?: number;
};

/** Listens until the person has really finished. Long speech is sent in parts, cut at a pause, and every part is kept in order. */
export function record({ write, words, done, level, writing, pause = 1800, patience = 30000 }: Options): Ear {
  const parts: string[] = [], jobs: Promise<void>[] = [];
  let over = false, silent = false, busy = false, stream: MediaStream | null = null, recorder: MediaRecorder | null = null, timer: Any;
  let spoke = false, began = 0, partBegan = 0, lastLoud = 0;
  const text = () => parts.filter(Boolean).join(" ").trim();
  const release = () => { clearInterval(timer); stream?.getTracks().forEach((t) => t.stop()); level?.(0); };
  const fail = (problem: string) => { if (over) return; over = true; release(); done("", problem); };

  function startPart() {
    const chunks: Blob[] = [], mine = parts.length;
    let worth = false;
    parts.push("");
    partBegan = Date.now();
    const mic = recorder = new MediaRecorder(stream!);
    mic.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
    jobs.push(new Promise((finished) => {
      mic.onstop = async () => {
        worth = spoke || Date.now() - partBegan > 700;
        if (silent || !worth || !chunks.length) return finished();
        try { parts[mine] = await write(await toWav(new Blob(chunks, { type: mic.mimeType }))); if (!silent) words(text()); } catch { busy = true; }
        finished();
      };
    }));
    mic.start();
  }
  async function finish(tell = true) {
    if (over) return;
    over = true; silent = !tell;
    try { recorder?.state !== "inactive" && recorder?.stop(); } catch { /* already closed */ }
    release();
    if (!tell) return;
    writing?.();
    await Promise.all(jobs);
    if (silent) return;
    done(text(), text() ? "" : busy ? "The AI voice is busy right now." : SILENT, busy && !text());
  }

  (async () => {
    try { stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } }); }
    catch (e: Any) { return fail(e.name === "NotFoundError" ? "No microphone was found. You can type instead." : e.name === "NotReadableError" ? "Another app is using the microphone. Close it, or type instead." : BLOCKED); }
    if (over) return release();
    const ear = wake()!.createAnalyser(), samples = new Float32Array(1024);
    ear.fftSize = 1024;
    wake()!.createMediaStreamSource(stream).connect(ear);
    began = lastLoud = Date.now();
    startPart();
    let room = 0.006, loudFor = 0; // `room` is how noisy the room is. It follows the quietest moments.
    timer = setInterval(() => {
      ear.getFloatTimeDomainData(samples);
      const loud = Math.sqrt(samples.reduce((sum, s) => sum + s * s, 0) / samples.length), now = Date.now();
      room = loud < room ? loud * 0.3 + room * 0.7 : Math.min(room * 1.004, 0.03);
      const voice = loud > Math.max(0.01, room * 2.6);
      level?.(Math.min(1, loud * 9));
      loudFor = voice ? loudFor + 50 : 0;
      if (voice) lastLoud = now;
      if (loudFor >= 150) spoke = true;
      const quiet = now - lastLoud, part = now - partBegan;
      if (now - began > LONGEST || (spoke && quiet > pause) || (!spoke && now - began > patience)) finish();
      else if (part > LONGEST_PART || (part > PART && quiet > 350)) { recorder!.stop(); startPart(); }
    }, 50);
  })();
  return { finish: () => finish(), cancel: () => { silent = true; finish(false); } };
}

let playing: AudioBufferSourceNode | null = null, turn = 0;
export function hush() { turn++; try { playing?.stop(); } catch { /* already ended */ } playing = null; }

/** Plays one chat message in the AI voice. Returns false if it could not, so that the browser can read it instead. */
export async function play(address: string, seq: number, started: () => void = () => {}): Promise<boolean | null> {
  hush();
  const mine = turn;
  try {
    const answer = await fetch(`/api/voice/${address}/${seq}`);
    if (!answer.ok) return mine === turn ? false : null;
    const sound = await wake()!.decodeAudioData(await answer.arrayBuffer());
    if (mine !== turn) return null;
    started();
    return await new Promise((done) => {
      const source = playing = wake()!.createBufferSource();
      source.buffer = sound; source.connect(wake()!.destination);
      const end = () => { clearTimeout(guard); done(mine === turn ? true : null); };
      const guard = setTimeout(end, sound.duration * 1000 + 1500); // go on even if the browser forgets to say it ended
      source.onended = end; source.start();
    });
  } catch { return mine === turn ? false : null; }
}

// ---- permission, asked once
const ASKED = "briefbox-voice";
export const agreed = () => { try { return localStorage.getItem(ASKED) === "yes"; } catch { return false; } };
export const agree = () => { try { localStorage.setItem(ASKED, "yes"); } catch { /* asks again next time */ } };
export const remembered = () => { try { return localStorage.getItem("briefbox-language") || "en-IN"; } catch { return "en-IN"; } };
export const remember = (l: string) => { try { localStorage.setItem("briefbox-language", l); } catch { /* not kept */ } };
