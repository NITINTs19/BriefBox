import { createRoot } from "react-dom/client";
import { Home } from "./Home";
import { Project } from "./Project";
import "./styles.css";

const match = location.pathname.match(/^\/(p|c)\/([\w-]+)$/);
createRoot(document.getElementById("root")!).render(match ? <Project address={match[2]} /> : <Home />);
