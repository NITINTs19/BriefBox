import { useState } from "react";
import { Any, call } from "./api";
import { Problem, useForm, useSession } from "./ui";

export function Profile() {
  const { user, setUser } = useSession();
  const [f, setF] = useState<Any>({ ...user, skills: (user.skills || []).join(", "), rate: user.rate || "" });
  const [saved, setSaved] = useState(false);
  const set = (key: string) => (e: Any) => { setSaved(false); setF({ ...f, [key]: e.target.value }); };
  const work = (i: number, key: string, value: string) => { setSaved(false); setF({ ...f, works: f.works.map((w: Any, n: number) => n === i ? { ...w, [key]: value } : w) }); };
  const { busy, error, submit } = useForm(async () => { setUser(await call("/profile", { ...f, skills: f.skills.split(","), rate: Number(f.rate || 0) })); setSaved(true); });
  const freelancer = user.role === "freelancer";
  return (
    <main className="board slim">
      <h1>Profile</h1>
      <p className="lead">{freelancer ? "Clients see this next to your proposals." : "Freelancers see your name next to your projects."} Your email stays private.</p>
      <form onSubmit={submit}>
        <label>Name<input id="p-name" required maxLength={60} value={f.name} onChange={set("name")} /></label>
        {freelancer && <>
          <label>What you do, in one line<input id="p-headline" maxLength={100} value={f.headline} onChange={set("headline")} placeholder="Websites for small shops" /></label>
          <label>Skills, separated by commas<input id="p-skills" value={f.skills} onChange={set("skills")} placeholder="React, Python, Figma" /></label>
          <label>Starting price (₹)<input id="p-rate" type="number" min={0} value={f.rate} onChange={set("rate")} /></label>
          <label>About you<textarea id="p-about" rows={4} maxLength={800} value={f.about} onChange={set("about")} /></label>
          <h2>Earlier work</h2>
          {f.works.map((w: Any, i: number) => <fieldset key={i} className="panel">
            <label>Project<input maxLength={80} value={w.title} onChange={(e) => work(i, "title", e.target.value)} /></label>
            <label>What you did<input maxLength={300} value={w.did} onChange={(e) => work(i, "did", e.target.value)} /></label>
            <label>Link<input type="url" maxLength={300} value={w.link} onChange={(e) => work(i, "link", e.target.value)} placeholder="https://" /></label>
            <button type="button" className="link" onClick={() => setF({ ...f, works: f.works.filter((_: Any, n: number) => n !== i) })}>Remove this work</button></fieldset>)}
          {f.works.length < 8 && <button type="button" onClick={() => setF({ ...f, works: [...f.works, { title: "", did: "", link: "" }] })}>Add earlier work</button>}
        </>}
        <Problem text={error} />
        <p><button className="main" disabled={busy}>Save profile</button> {saved && <span role="status">Profile saved.</span>}</p>
      </form>
    </main>
  );
}
