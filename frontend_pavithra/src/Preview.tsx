import { useState } from "react";
import { Any } from "./api";
import { Decision } from "./Decision";

const VIEWS: Any = { customer: "As a customer", owner: "As the owner", problem: "When things go wrong", closing: "Before work starts" };
const COLOURS = ["#c9605b", "#e0a83f", "#5b8c7b", "#6d7fb3"];

function Scene({ name, item, data }: Any) {
  const picture = (n: number, tall = false) => (
    <svg viewBox="0 0 100 64" className={tall ? "tall" : ""} aria-hidden="true"><rect width="100" height="64" fill={COLOURS[n]} opacity=".18" /><circle cx="50" cy="32" r="17" fill={COLOURS[n]} /><circle cx="44" cy="27" r="5" fill="#fff" opacity=".5" /></svg>
  );
  if (name === "catalogue") return <div className="tiles">{[0, 1, 2, 3].map((n) => <div key={n}>{picture(n)}<span>{item} {n + 1}</span><b>₹{((n + 1) * 300).toLocaleString("en-IN")}</b></div>)}</div>;
  if (name === "item") return <div>{picture(0, true)}<h3>{item} 4</h3><p>₹1,200</p></div>;
  const price = (n: number) => "₹" + n.toLocaleString("en-IN");
  if (name === "cart") return <div className="bill"><p><span>{item} 4</span><b>{price(1200)}</b></p><p><span>{item} 2</span><b>{price(600)}</b></p><p className="total"><span>Total</span><b>{price(1800)}</b></p></div>;
  if (name === "checkout") return <div className="form" aria-hidden="true"><span>Name</span><span>Phone number</span></div>;
  if (name === "sold_out") return <div>{picture(0, true)}<h3>{item} 4</h3><p>0 left in your shop</p></div>;
  if (name === "calendar") {
    const answer = data.decisions.find((d: Any) => d.id === "notice")?.answer?.option;
    const block = answer ? Number(answer[1]) : 0;
    return <div className="days">{Array.from({ length: 10 }, (_, i) => i + 4).map((d) => <span key={d} className={block && d < 4 + block ? "off" : ""}>{d}</span>)}</div>;
  }
  return null;
}

export function Preview({ data, act, go }: Any) {
  const [step, setStep] = useState(0);
  const total = data.screens.length;
  const last = step >= total;
  const screen = data.screens[Math.min(step, total - 1)];
  const item = data.item.charAt(0).toUpperCase() + data.item.slice(1);
  const left = data.decisions.filter((d: Any) => d.state !== "skipped" && !d.answer);

  const unclear = data.points.filter((p: Any) => p.status === "unclear").length;

  return (
    <div className="preview">
      <aside>
        <h2>{data.role === "client" ? "Try your project before it is built" : "What your client sees"}</h2>
        <p>Walk through it as a customer, then as the owner, then on a day when things go wrong. Yellow boxes are decisions nobody has made yet.</p>
        <ol className="steps">
          {data.screens.map((s: Any, i: number) => {
            const open = data.decisions.some((d: Any) => d.screen === s.id && d.state !== "skipped" && !d.answer);
            return <li key={s.id}>{(i === 0 || data.screens[i - 1].view !== s.view) && <span className="view">{VIEWS[s.view]}</span>}
              <button aria-current={i === step ? "step" : undefined} onClick={() => setStep(i)}>{s.title}{open && <i title="Not decided yet" />}</button></li>;
          })}
        </ol>
      </aside>
      <div className="phone">
        <div className="phone-top"><b>Your project</b><span>Preview only</span></div>
        <div className="phone-body" key={step}>
          {last ? (
            <>
              <h3>{left.length ? `${left.length} still to decide` : "Every step is decided"}</h3>
              {left.length ? <><p>These stay as “To be confirmed” in the brief:</p><ul>{left.map((d: Any) => <li key={d.id}>{d.short}</li>)}</ul></> : <p>You have walked through the whole project before anyone built it.</p>}
              {unclear > 0 && <p>{unclear} unclear word{unclear > 1 ? "s" : ""} in the message still need an answer.</p>}
              {left.length + unclear > 0 && <button className="s-button" onClick={() => go("questions")}>Answer what is left</button>}
              <button className="s-button" onClick={() => go("brief")}>Read the brief</button>
            </>
          ) : (
            <>
              <span className="view">{VIEWS[screen.view]}</span>
              <h3>{screen.title}</h3>
              <p>{screen.text}</p>
              <Scene name={screen.scene} item={item} data={data} />
              {data.decisions.filter((d: Any) => d.screen === screen.id).map((d: Any) => <Decision key={d.id} d={d} act={act} />)}
            </>
          )}
        </div>
        <div className="phone-nav"><button disabled={!step} onClick={() => setStep(step - 1)}>Back</button><span>{Math.min(step + 1, total)} of {total}</span><button className="main" disabled={last} onClick={() => setStep(step + 1)}>Next</button></div>
      </div>
    </div>
  );
}
