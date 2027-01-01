import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Any, call } from "./api";
import { Auth } from "./Auth";
import { Dashboard } from "./Dashboard";
import { GuideBar, ReviewPage } from "./Guide";
import { Home } from "./Home";
import { Landing } from "./Landing";
import { Job, Jobs, People, Post } from "./Market";
import { Profile } from "./Profile";
import { Project } from "./Project";
import { Session, Shell, usePath } from "./ui";
import "./styles.css";
import "./platform.css";

function Page({ user }: { user: Any }) {
  const path = usePath();
  const [, first, second] = path.split("/");
  if ((first === "p" || first === "c") && second) return <Project key={second} address={second} guest />; // private links work without an account
  if (first === "try") return <Home />;
  if (first === "review") return <ReviewPage />;
  if ((first === "login" || first === "join") && (second === "client" || second === "freelancer") && !user) return <Auth key={path} mode={first} role={second} />;
  if (!user) return <Landing />;
  const client = user.role === "client";
  return (
    <Shell bar={user.demo && <GuideBar />}>
      {first === "w" && second ? <Project key={second} address={second} />
        : first === "post" && client ? <Post />
        : first === "me" ? <Profile />
        : first === "jobs" && !client ? (second ? <Job key={second} id={second} /> : <Jobs />)
        : first === "people" && client ? <People />
        : <Dashboard />}
    </Shell>
  );
}

function App() {
  const [user, setUser] = useState<Any>(undefined);
  const [step, setStepNow] = useState<number | null>(() => { try { const n = sessionStorage.getItem("step"); return n === null ? null : +n; } catch { return null; } });
  const setStep = (n: number | null) => { setStepNow(n); try { n === null ? sessionStorage.removeItem("step") : sessionStorage.setItem("step", String(n)); } catch { /* the guide still works without it */ } };
  useEffect(() => { call("/me").then((d) => setUser(d.user), () => setUser(null)); }, []);
  if (user === undefined) return null;
  return <Session.Provider value={{ user, setUser, step, setStep }}><Page user={user} /></Session.Provider>;
}

createRoot(document.getElementById("root")!).render(<App />);
