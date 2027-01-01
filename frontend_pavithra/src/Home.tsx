import { useState } from "react";
import { call } from "./api";
import { A, go, Logo } from "./ui";

const SAMPLES = [
  ["Clothing store", "I want to build an online clothing store."],
  ["Home baker", "Hi, I make cakes at home and take orders on WhatsApp. Need a website where people can see my cakes and order online. It should look premium. Want it before Pongal."],
  ["Very short", "Build a modern website quickly."],
  ["Clinic", "We need a 5 page website for our clinic with a contact form and photo gallery. Maybe online payment later. No login needed. We already have a logo. I will send the photos and text. We need it by 20 January 2027. Budget is Rs 15,000."],
];

export function Home() {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function start() {
    setBusy(true);
    setError("");
    try {
      const made = await call("/projects", { text });
      go("/p/" + made.key);
    } catch (e: any) {
      setError(e.message);
      setBusy(false);
    }
  }

  return (
    <div className="home">
      <header className="top"><A href="/" className="brand"><Logo /></A></header>
      <main>
        <h1>One message can mean thousands of different projects.</h1>
        <p className="lead">Paste what your client sent. BriefBox shows what is clear, what is not, and lets the client decide the rest before anyone starts work.</p>
        <label htmlFor="request">Client’s message</label>
        <textarea id="request" rows={7} maxLength={5000} value={text} onChange={(e) => setText(e.target.value)} placeholder="Paste a chat message or an email" />
        <div className="row spread">
          <div className="row samples"><span>Try an example:</span>
            {SAMPLES.map(([name, sample]) => <button key={name} className="link" onClick={() => setText(sample)}>{name}</button>)}
          </div>
          <button className="main" disabled={busy || text.trim().length < 5} onClick={start}>{busy ? "Reading the message" : "Read the message"}</button>
        </div>
        {error && <p className="error" role="alert">{error}</p>}
        <p className="small">Remove names, phone numbers and other private details first. No account is needed. Anyone with your project link can open the project.</p>
      </main>
    </div>
  );
}
