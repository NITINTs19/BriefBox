import { useState } from "react";
import { call } from "./api";
import { A, go, Logo, Problem, useForm, useSession } from "./ui";

/** Sign-in and sign-up. Clients and freelancers have separate pages and separate accounts. */
export function Auth({ mode, role }: { mode: string; role: string }) {
  const { setUser } = useSession();
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const demo = useForm(async () => { const made = await call("/demo", { role }); setUser(made.user); go("/"); });
  const isNew = mode === "join", other = role === "client" ? "freelancer" : "client";
  const set = (key: string) => (e: any) => setForm({ ...form, [key]: e.target.value });
  const { busy, error, submit } = useForm(async () => {
    const made = await call(isNew ? "/register" : "/login", { ...form, role });
    setUser(made.user);
    go(isNew && role === "freelancer" ? "/me" : "/");
  });
  return (
    <div className={"auth " + role}>
      <div className="auth-side"><A href="/"><Logo /></A>
        <h1>{role === "client" ? "Get the project you have in mind" : "Price the work you will really do"}</h1>
        <p>{role === "client" ? "Post projects, decide open points, choose a freelancer and approve the brief." : "Find projects with a clear brief, send proposals and keep every change on record."}</p></div>
      <main>
        <div className="judge-note"><p><b>Judge or visitor?</b> You don’t need a password.</p><button disabled={demo.busy} onClick={() => demo.submit()}>Open a sample {role} account</button><Problem text={demo.error} /></div>
        <form onSubmit={submit}>
          <h2>{isNew ? "Create your" : "Sign in to your"} {role} account</h2>
          {isNew && <label>Your name<input id="name" autoComplete="name" required maxLength={60} value={form.name} onChange={set("name")} /></label>}
          <label>Email<input id="email" type="email" autoComplete="email" required value={form.email} onChange={set("email")} /></label>
          <label>Password<input id="password" type="password" autoComplete={isNew ? "new-password" : "current-password"} required minLength={isNew ? 8 : 1} value={form.password} onChange={set("password")} />{isNew && <span className="small">At least 8 characters. There is no password reset yet, so keep it safe.</span>}</label>
          <Problem text={error} />
          <button className="main" disabled={busy}>{busy ? "One moment" : isNew ? "Create account" : "Sign in"}</button>
        </form>
        <p>{isNew ? "Already have an account?" : "New here?"} <A href={`/${isNew ? "login" : "join"}/${role}`}>{isNew ? "Sign in" : "Create an account"}</A></p>
        <p>Are you a {other}? <A href={`/${mode}/${other}`}>Go to the {other} page</A></p>
      </main>
    </div>
  );
}
