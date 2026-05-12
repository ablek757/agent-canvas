import { useEffect } from "react";
import { Palette } from "./components/Palette";
import { Canvas } from "./components/Canvas";
import { Inspector } from "./components/Inspector";
import { useStore } from "./store/useStore";

export default function App() {
  const { bootstrap, save, runCurrent, run, currentId } = useStore();

  useEffect(() => {
    bootstrap().catch((e) => console.error("bootstrap", e));
  }, [bootstrap]);

  return (
    <div className="app-shell">
      <header className="topbar">
        <h1>Agent Canvas <span style={{ color: "var(--muted)", fontWeight: 400 }}>· local-first AI workflow builder</span></h1>
        <div className="actions">
          <span style={{ color: "var(--muted)", fontSize: 12 }}>
            {run ? `run #${run.id} · ${run.status}` : currentId ? "ready" : "loading…"}
          </span>
          <button onClick={() => save()}>Save</button>
          <button className="primary" onClick={() => runCurrent()} disabled={currentId == null}>
            ▶ Run
          </button>
        </div>
      </header>
      <Palette />
      <Canvas />
      <Inspector />
    </div>
  );
}
