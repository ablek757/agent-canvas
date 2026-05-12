import { useEffect } from "react";
import { useStore } from "../store/useStore";

export function Inspector() {
  const {
    nodes,
    nodeTypes,
    selectedNodeId,
    updateNodeConfig,
    updateNodeLabel,
    removeNode,
    logs,
    run,
    runs,
    runDetail,
    inspectorTab,
    setInspectorTab,
    refreshRuns,
    loadRunDetail,
  } = useStore();

  useEffect(() => {
    if (inspectorTab === "history") refreshRuns();
  }, [inspectorTab, refreshRuns]);

  const node = nodes.find((n) => n.id === selectedNodeId);
  const meta = node ? nodeTypes.find((t) => t.type === node.data.type) : null;
  const nodeLogs = selectedNodeId ? logs.filter((l) => l.nodeId === selectedNodeId) : logs;

  return (
    <aside className="inspector">
      <div className="tabs">
        <button
          className={inspectorTab === "inspect" ? "tab active" : "tab"}
          onClick={() => setInspectorTab("inspect")}
        >
          Inspect
        </button>
        <button
          className={inspectorTab === "history" ? "tab active" : "tab"}
          onClick={() => setInspectorTab("history")}
        >
          History {runs.length > 0 && <span className="count">{runs.length}</span>}
        </button>
      </div>

      {inspectorTab === "inspect" && (
        <InspectPanel
          node={node}
          meta={meta}
          updateNodeConfig={updateNodeConfig}
          updateNodeLabel={updateNodeLabel}
          removeNode={removeNode}
          logs={nodeLogs}
          run={run}
        />
      )}

      {inspectorTab === "history" && (
        <HistoryPanel
          runs={runs}
          detail={runDetail}
          onSelect={loadRunDetail}
          onRefresh={refreshRuns}
        />
      )}
    </aside>
  );
}

function InspectPanel({ node, meta, updateNodeConfig, updateNodeLabel, removeNode, logs, run }: any) {
  return (
    <>
      {node && meta ? (
        <>
          <h3>Node</h3>
          <label>Label</label>
          <input value={node.data.label} onChange={(e) => updateNodeLabel(node.id, e.target.value)} />
          <label>Type</label>
          <input value={meta.title} readOnly />

          <h3>Config</h3>
          {Object.entries(meta.config_schema.properties || {}).map(([key, schema]) => {
            const s = schema as any;
            const value = node.data.config[key] ?? s.default ?? "";
            if (Array.isArray(s.enum)) {
              return (
                <div key={key}>
                  <label>{key}</label>
                  <select value={value} onChange={(e) => updateNodeConfig(node.id, { [key]: e.target.value })}>
                    {s.enum.map((opt: string) => (
                      <option key={opt} value={opt}>{opt}</option>
                    ))}
                  </select>
                </div>
              );
            }
            if (s.type === "integer" || s.type === "number") {
              return (
                <div key={key}>
                  <label>{key}</label>
                  <input
                    type="number"
                    value={value}
                    onChange={(e) => updateNodeConfig(node.id, { [key]: Number(e.target.value) })}
                  />
                </div>
              );
            }
            return (
              <div key={key}>
                <label>{key}</label>
                <textarea
                  value={value}
                  onChange={(e) => updateNodeConfig(node.id, { [key]: e.target.value })}
                />
              </div>
            );
          })}
          <button onClick={() => removeNode(node.id)} style={{ marginTop: 12, color: "var(--failed)" }}>
            Delete node
          </button>
        </>
      ) : (
        <>
          <h3>Workflow</h3>
          <p style={{ color: "var(--muted)", fontSize: 12 }}>
            Select a node to edit its config. Use the run button on the top bar
            to execute the canvas — node statuses update live below.
          </p>
        </>
      )}

      <h3>Live log {run && <span style={{ color: "var(--muted)", fontSize: 11 }}>#{run.id}</span>}</h3>
      <div className="logs">
        {logs.length === 0 && <div style={{ color: "var(--muted)", fontSize: 12 }}>No events yet.</div>}
        {logs.map((l: any, i: number) => (
          <div key={i} className="entry">
            <div>
              <span className="nid">{l.nodeId}</span>{" "}
              <span style={{ color: "var(--muted)" }}>· {l.status}</span>
            </div>
            <pre>{JSON.stringify(l.payload, null, 2)}</pre>
          </div>
        ))}
      </div>
    </>
  );
}

function HistoryPanel({ runs, detail, onSelect, onRefresh }: any) {
  return (
    <>
      <div className="history-head">
        <h3 style={{ margin: 0 }}>Runs</h3>
        <button onClick={onRefresh}>↻</button>
      </div>
      {runs.length === 0 && (
        <p style={{ color: "var(--muted)", fontSize: 12 }}>No runs yet. Hit ▶ Run to create one.</p>
      )}
      <ul className="run-list">
        {runs.map((r: any) => (
          <li
            key={r.id}
            className={`run-item ${detail?.id === r.id ? "active" : ""}`}
            onClick={() => onSelect(r.id)}
          >
            <div className="row">
              <span className="rid">#{r.id}</span>
              <span className={`badge ${r.status}`}>{r.status}</span>
            </div>
            <div className="row sub">
              <span>{r.started_at ? new Date(r.started_at + "Z").toLocaleString() : "—"}</span>
              <span>{r.node_logs?.length ?? 0} nodes</span>
            </div>
          </li>
        ))}
      </ul>

      {detail && (
        <>
          <h3>Run #{detail.id} detail</h3>
          {detail.error && (
            <div className="err">{detail.error}</div>
          )}
          <div className="logs">
            {detail.node_logs.map((n: any) => (
              <div key={n.id} className="entry">
                <div>
                  <span className="nid">{n.node_id}</span>{" "}
                  <span className={`badge inline ${n.status}`}>{n.status}</span>
                </div>
                {n.message && <pre style={{ color: "var(--failed)" }}>{n.message}</pre>}
                {Object.keys(n.input || {}).length > 0 && (
                  <details>
                    <summary>input</summary>
                    <pre>{JSON.stringify(n.input, null, 2)}</pre>
                  </details>
                )}
                {Object.keys(n.output || {}).length > 0 && (
                  <details open>
                    <summary>output</summary>
                    <pre>{JSON.stringify(n.output, null, 2)}</pre>
                  </details>
                )}
              </div>
            ))}
          </div>
        </>
      )}
    </>
  );
}
