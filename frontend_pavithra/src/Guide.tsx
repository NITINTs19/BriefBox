import { useState } from "react";
import { Any, call } from "./api";
import { A, go, Logo, Problem, useSession } from "./ui";

// The review path. Each step opens the right sample account on the right screen, so nobody needs a password.
type Step = { role: "client" | "freelancer"; title: string; do: string; see: string; to: (s: Any) => string };
const small = () => innerWidth <= 1180; // the chat is its own page on small screens
export const STEPS: Step[] = [
  { role: "client", title: "See how unclear a normal message is", do: "Press Choose or Next in the preview until you see a yellow box, and answer it.", see: "The number of possible projects at the top gets smaller.", to: (s) => `/w/${s.cakes}/preview` },
  { role: "client", title: "Answer in your own language", do: "In the chat, tap an option or type “Half payment now, balance delivery apo”. Then press the suggested answer to save it.", see: "The assistant understands the mix of Tamil and English, and the point leaves the open list.", to: (s) => `/w/${s.cakes}/${small() ? "chat" : "questions"}` },
  { role: "freelancer", title: "Price the work as a freelancer", do: "Read what is included and what is still open, then send a price, a lowest price and a number of days.", see: "The freelancer knows what the work is before giving a price.", to: (s) => `/jobs/${s.shop}` },
  { role: "client", title: "Compare proposals for one brief", do: "Read the proposals for the clothing store and choose one.", see: "Everyone priced the same brief. Nobody’s lowest price is shown to the client.", to: (s) => `/w/${s.shop}/proposals` },
  { role: "client", title: "Read a brief that both sides approved", do: "Look through the tuition centre brief. The Approve page shows the saved version.", see: "One possible project is left, and a list of what is not included.", to: (s) => `/w/${s.tuition}/brief` },
  { role: "client", title: "Check a later request", do: "Look at the request for online payment, then ask for a change of your own.", see: "It is marked major, with the reason: the brief says online payment is not included.", to: (s) => `/w/${s.tuition}/changes` },
];

/** Opens a step. Makes the sample accounts on the first visit, and changes side when the step needs it. */
export function useGuide() {
  const { user, setUser, step, setStep } = useSession();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const start = (number: number, fresh = false) => async () => {
    setBusy(true); setError("");
    try { await move(number, fresh); } catch (e: any) { setError(e.message); }
    setBusy(false);
  };
  const move = async (number: number, fresh: boolean) => {
    const { role, to } = STEPS[number];
    let who = user;
    if (fresh || !who?.samples?.cakes) who = (await call("/demo", { role })).user;
    else if (who.role !== role) who = (await call("/demo/switch", {})).user;
    setStep(number);
    setUser(who);
    go(to(who.samples));
  };
  return { step, setStep, start, busy, error };
}

/** The list of steps, on the start page and at /review. */
export function Guide() {
  const { user } = useSession();
  const { start, busy, error } = useGuide();
  return (
    <section className="guide" id="review">
      <div className="guide-head">
        <h2>Review BriefBox in about three minutes</h2>
        <p>You don’t need a username or password. Each button opens a sample account on the right screen. You get your own private copy, so change anything you like.</p>
        {user && !user.demo && <p>You are signed in to your own account. A step signs you out of it and opens a sample account.</p>}
        <button className="main" disabled={busy} onClick={start(0, true)}>Start with step 1</button>
      </div>
      <ol>{STEPS.map((s, n) => (
        <li key={s.title} className={s.role}>
          <div><h3>{s.title}</h3><p>{s.do}</p><p className="see">{s.see}</p></div>
          <button disabled={busy} onClick={start(n)}>Open as {s.role === "client" ? "the client" : "the freelancer"}</button>
        </li>))}</ol>
      <Problem text={error} />
      <p className="guide-foot">The people, messages and prices in the sample accounts are made up. The rest is the working product: the counts, briefs, change checks and AI replies are made while you use it.</p>
    </section>
  );
}

export const ReviewPage = () => (
  <div className="landing">
    <header className="land-top"><A href="/" className="brand"><Logo /></A><nav aria-label="Pages"><A href="/">Start page</A></nav></header>
    <Guide />
  </div>
);

/** A line above every page of a sample account: who you are, what to try now, and the next step. */
export function GuideBar() {
  const { user } = useSession();
  const { step, setStep, start, busy, error } = useGuide();
  const now = step === null ? null : STEPS[step];
  return (
    <div className="guide-bar" role="region" aria-label="Review guide">
      {now ? <p><b>Step {step + 1} of {STEPS.length}: {now.title}.</b> {now.do} <span>{now.see}</span></p>
        : <p><b>Sample account: {user.name.replace(" (sample)", "")}, a {user.role}.</b> Try anything. Nothing here is real, and only you can see this copy.</p>}
      <div className="row">
        {now ? <>
          {step > 0 && <button disabled={busy} onClick={start(step - 1)}>Back</button>}
          {step < STEPS.length - 1 ? <button className="main" disabled={busy} onClick={start(step + 1)}>Next step</button> : <button className="main" onClick={() => { setStep(null); go("/"); }}>Finish</button>}
          {step < STEPS.length - 1 && <button className="link" onClick={() => setStep(null)}>Close guide</button>}
        </> : <><button className="main" disabled={busy} onClick={start(0)}>Start the review guide</button><button className="link" disabled={busy} onClick={start(0, true)}>Reset the samples</button></>}
      </div>
      <Problem text={error} />
    </div>
  );
}
