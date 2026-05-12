import { useStore } from "../store/useStore";

export function Palette() {
  const { nodeTypes, workflows, currentId, selectWorkflow, newWorkflow } = useStore();

  const onDragStart = (e: React.DragEvent, type: string) => {
    e.dataTransfer.setData("application/agent-canvas-type", type);
    e.dataTransfer.effectAllowed = "move";
  };

  return (
    <aside className="sidebar">
      <h3>Workflows</h3>
      <select
        value={currentId ?? ""}
        onChange={(e) => selectWorkflow(Number(e.target.value))}
        style={{ width: "100%" }}
      >
        {workflows.map((w) => (
          <option key={w.id} value={w.id}>{w.name}</option>
        ))}
      </select>
      <button onClick={newWorkflow} style={{ marginTop: 8, width: "100%" }}>+ New workflow</button>

      <h3>Node types</h3>
      {nodeTypes.map((t) => (
        <div
          key={t.type}
          className="palette-item"
          draggable
          onDragStart={(e) => onDragStart(e, t.type)}
          title={t.description}
        >
          {t.title}
          <small>{t.description}</small>
        </div>
      ))}
      <p style={{ color: "var(--muted)", fontSize: 11, marginTop: 12 }}>
        Drag a node onto the canvas. Connect output → input by dragging between
        handles.
      </p>
    </aside>
  );
}
