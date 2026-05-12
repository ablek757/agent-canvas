export type Port = { name: string; type: string; description?: string };

export type NodeType = {
  type: string;
  title: string;
  category: string;
  description: string;
  inputs: Port[];
  outputs: Port[];
  config_schema: { type: string; properties: Record<string, any> };
};

export type GraphNode = {
  id: string;
  type: string;
  position: { x: number; y: number };
  config: Record<string, any>;
  label?: string | null;
};

export type GraphEdge = {
  id: string;
  source: string;
  target: string;
  source_handle?: string | null;
  target_handle?: string | null;
};

export type Graph = { nodes: GraphNode[]; edges: GraphEdge[] };

export type Workflow = {
  id: number;
  name: string;
  description: string;
  graph: Graph;
  created_at: string;
  updated_at: string;
};

export type NodeLog = {
  id: number;
  node_id: string;
  status: "pending" | "running" | "success" | "failed";
  input: Record<string, any>;
  output: Record<string, any>;
  message: string;
  started_at: string | null;
  finished_at: string | null;
};

export type Run = {
  id: number;
  workflow_id: number;
  status: "pending" | "running" | "success" | "failed";
  started_at: string | null;
  finished_at: string | null;
  error: string;
  node_logs: NodeLog[];
};

const base = "/api";

async function http<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(base + path, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json();
}

export const api = {
  nodeTypes: () => http<NodeType[]>("/node-types"),
  listWorkflows: () => http<Workflow[]>("/workflows"),
  getWorkflow: (id: number) => http<Workflow>(`/workflows/${id}`),
  createWorkflow: (body: { name: string; description?: string; graph?: Graph }) =>
    http<Workflow>("/workflows", { method: "POST", body: JSON.stringify(body) }),
  updateWorkflow: (id: number, body: Partial<{ name: string; description: string; graph: Graph }>) =>
    http<Workflow>(`/workflows/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteWorkflow: (id: number) => http<{ ok: boolean }>(`/workflows/${id}`, { method: "DELETE" }),
  runWorkflow: (id: number) => http<Run>(`/workflows/${id}/run`, { method: "POST" }),
  listRuns: (wid: number) => http<Run[]>(`/workflows/${wid}/runs`),
  getRun: (rid: number) => http<Run>(`/runs/${rid}`),
};

export function openRunStream(runId: number, onEvent: (ev: any) => void): WebSocket {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${location.host}/ws/runs/${runId}`);
  ws.onmessage = (m) => {
    try {
      onEvent(JSON.parse(m.data));
    } catch {
      /* ignore non-json */
    }
  };
  return ws;
}
