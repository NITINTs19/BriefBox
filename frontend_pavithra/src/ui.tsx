import { createContext, ReactNode, useContext, useEffect, useState } from "react";
import { Any, call } from "./api";

// ---- pages: a small router, so the browser's back button and shared addresses work
export function go(path: string) { history.pushState(null, "", path); dispatchEvent(new PopStateEvent("popstate")); window.scrollTo(0, 0); }
export function usePath() {
  const [path, setPath] = useState(location.pathname);
  useEffect(() => { const moved = () => setPath(location.pathname); addEventListener("popstate", moved); return () => removeEventListener("popstate", moved); }, []);
  return path;
}
export function A({ href, children, ...rest }: Any) {
  return <a href={href} {...rest} onClick={(e) => { if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return; e.preventDefault(); go(href); }}>{children}</a>;
}

// ---- who is signed in
export const Session = createContext<Any>({ user: null, setUser: () => {}, step: null, setStep: () => {} });
export const useSession = () => useContext(Session);

/** Loads something from the API and keeps the error beside it. */
export function useData(path: string) {
  const [data, setData] = useState<Any>(null);
  const [error, setError] = useState("");
  const load = () => call(path).then((d) => { setData(d); setError(""); }, (e) => setError(e.message));
  useEffect(() => { setData(null); setError(""); load(); }, [path]);
  return { data, error, load, setData };
}

export function useForm(send: () => Promise<void>) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const submit = async (e?: Any) => { e?.preventDefault(); setBusy(true); setError(""); try { await send(); } catch (x: any) { setError(x.message); } setBusy(false); };
  return { busy, error, submit };
}

export const Problem = ({ text }: { text: string }) => text ? <p className="error" role="alert">{text}</p> : null;

const ICONS: Any = {
  home: "M4 11l8-7 8 7v9H4zM10 20v-6h4v6", plus: "M12 5v14M5 12h14", search: "M11 4a7 7 0 100 14 7 7 0 000-14zM16 16l5 5", people: "M9 5a3.5 3.5 0 100 7 3.5 3.5 0 000-7zM3 20c0-4 3-6 6-6s6 2 6 6M16 5.5a3.5 3.5 0 010 6.5M18 14.5c2 .8 3 2.700 3 5.500",
  me: "M12 4a4 4 0 100 8 4 4 0 000-8zM4 21c0-5 4-7 8-7s8 2 8 7", mic: "M12 3a3 3 0 013 3v6a3 3 0 01-6 0V6a3 3 0 013-3zM5 11a7 7 0 0014 0M12 18v3", send: "M4 12l16-8-6 16-3-7z", sound: "M4 9v6h4l5 4V5L8 9zM17 8.500a5 5 0 010 7", chat: "M4 5h16v11H10l-5 4v-4H4z",
};
export const Icon = ({ name }: { name: string }) => <svg className="icon" viewBox="0 0 24 24" aria-hidden="true"><path d={ICONS[name]} /></svg>;
export const Logo = () => <span className="logo"><svg viewBox="0 0 32 32" aria-hidden="true"><rect x="4" y="4" width="24" height="24" rx="4" /></svg>BriefBox</span>;

const NAV: Any = {
  client: [["/", "home", "My projects"], ["/post", "plus", "Post a project"], ["/people", "people", "Freelancers"], ["/me", "me", "Profile"]],
  freelancer: [["/", "home", "My projects"], ["/jobs", "search", "Find work"], ["/me", "me", "Profile"]],
};

/** The frame around every signed-in page. The menu depends on the role. */
export function Shell({ children, bar }: { children: ReactNode; bar?: ReactNode }) {
  const { user, setUser, setStep } = useSession();
  const path = usePath();
  const swap = async (where: string, body: object = {}) => { const made = await call(where, body); setStep(null); setUser(made.user); go("/"); };
  return (
    <div className={"shell " + user.role}>
      <aside className="rail">
        <A href="/" className="rail-logo"><Logo /></A>
        <nav aria-label="Main">{NAV[user.role].map(([href, icon, name]: string[]) => <A key={href} href={href} aria-current={(href === "/" ? path === "/" || path.startsWith("/w/") : path.startsWith(href)) ? "page" : undefined}><Icon name={icon} /><span>{name}</span></A>)}</nav>
        <div className="rail-me">
          <b>{user.name}</b><span>{user.role === "client" ? "Client account" : "Freelancer account"}</span>
          {user.demo && <button onClick={() => swap("/demo/switch")}>{user.role === "client" ? "Freelancer" : "Client"} side</button>}
          <button className="plain" onClick={() => swap("/logout")}>{user.demo ? "Leave" : "Sign out"}</button>
        </div>
      </aside>
      <div className="stage">{bar}{children}</div>
    </div>
  );
}

export const initials = (name: string) => name.replace(/\(.*/, "").trim().split(/\s+/).map((w) => w[0]).slice(0, 2).join("").toUpperCase();
