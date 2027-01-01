import { useState } from "react";
import { call } from "./api";
import { Guide } from "./Guide";
import { A, go, Logo, Problem, useForm, useSession } from "./ui";

// The real questions and counts for this message, from the online ordering set.
const STEPS: [string, string[], number][] = [
  ["What can a customer change on an order?", ["Size, type and a note", "Only a short note"], 1701],
  ["How early must they order?", ["1 day", "2 days"], 567],
  ["When does the customer pay?", ["All of it, when ordering", "Half now, half on delivery"], 243],
  ["How do you hear about a new order?", ["A WhatsApp message", "An email"], 81],
  ["Saturday is already full. What happens?", ["Stop at a daily limit", "Keep accepting"], 27],
  ["A customer cancels the evening before.", ["Refund only if 2 days early", "No refund"], 9],
  ["Who gives the photos and text?", ["I will send them", "The freelancer arranges both"], 3],
  ["When is the project finished?", ["When every step works on a phone", "After 10 real orders"], 1],
];

function Countdown() {
  const [picked, setPicked] = useState<string[]>([]);
  const step = STEPS[picked.length];
  const count = picked.length ? STEPS[picked.length - 1][2] : 5103;
  return (
    <div className="count">
      <p className="said">“I make cakes at home and take orders on WhatsApp. Need a website where people can order online.”</p>
      <p className="count-number" aria-live="polite"><b>{count.toLocaleString("en-IN")}</b> project{count > 1 ? "s" : ""} this message can still mean</p>
      {step ? <div className="gap"><h3>{step[0]}</h3>{step[1].map((o) => <button key={o} onClick={() => setPicked([...picked, o])}>{o}</button>)}</div>
        : <div className="count-done"><h3>Now it means one project.</h3><p>Both sides can price it, approve it and start.</p><button onClick={() => setPicked([])}>Start over</button></div>}
      <ul className="count-list">{picked.map((p) => <li key={p}>{p}</li>)}</ul>
    </div>
  );
}

const SIDES = [
  ["client", "For clients", "Describe your project the way you talk. Decide the rest on a screen you can tap through.",
    ["Post your project in your own words", "Try a preview and decide what is missing", "Compare proposals for the same clear brief", "Approve one brief and one price"]],
  ["freelancer", "For freelancers", "See what a project really includes before you give a price.",
    ["Find projects that already have a brief", "See which points are still open", "Send a price, and keep your lowest price private", "Check every later change against the brief"]],
] as const;

export function Landing() {
  const { setUser } = useSession();
  const [role, setRole] = useState("client");
  const demo = useForm(async () => { const made = await call("/demo", { role }); setUser(made.user); go("/"); });
  return (
    <div className="landing">
      <header className="land-top"><Logo /><nav aria-label="Accounts"><A href="/login/client">Client sign in</A><A href="/login/freelancer">Freelancer sign in</A></nav></header>
      <div className="judge"><p><b>Judge or visitor?</b> You don’t need a username or password.</p><button className="main" onClick={() => document.getElementById("review")?.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" })}>See the review guide</button></div>
      <section className="hero">
        <div>
          <h1>Agree on the project before anyone builds it</h1>
          <p>BriefBox is a freelancing platform where a short message becomes a clear brief. Clients decide the missing points, freelancers price the real work, and both approve the same version.</p>
          <div className="row"><A href="/join/client" className="button main">Hire a freelancer</A><A href="/join/freelancer" className="button">Find work</A></div>
          <form className="sample" onSubmit={demo.submit}>
            <span>Look around without an account:</span>
            <button disabled={demo.busy} onClick={() => setRole("client")}>Try as a client</button>
            <button disabled={demo.busy} onClick={() => setRole("freelancer")}>Try as a freelancer</button>
          </form>
          <Problem text={demo.error} />
        </div>
        <Countdown />
      </section>
      <Guide />
      <section className="sides">{SIDES.map(([id, title, line, steps]) => (
        <div key={id} className={id}><h2>{title}</h2><p>{line}</p><ol>{steps.map((s) => <li key={s}>{s}</li>)}</ol><A href={"/join/" + id} className="button">{id === "client" ? "Create a client account" : "Create a freelancer account"}</A></div>))}
      </section>
      <footer className="land-foot"><p>You can also <A href="/try">make a brief from one message</A> without an account and share it with a private link.</p><p>Made by team Zero Guesswork, Rajalakshmi Engineering College.</p></footer>
    </div>
  );
}
