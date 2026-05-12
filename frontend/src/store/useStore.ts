import { create } from "zustand";
import type { Edge, Node } from "@xyflow/react";
import { api, openRunStream, type NodeType, type Workflow, type Run, type NodeLog } from "../api/client";

export type AgentNodeData = {
  label: string;
  type: string;
  config: Record<string, any>;
  status?: "pending" | "running" | "success" | "failed" | "skipped";
};

type State = {
  nodeTypes: NodeType[];
  workflows: Workflow[];
  currentId: number | null;
  nodes: Node<AgentNodeData>[];
  edges: Edge[];
  selectedNodeId: string | null;
  run: Run | null;
  logs: { nodeId: string; status: string; payload: any; ts: number }[];
  ws: WebSocket | null;

  runs: Run[];
  runDetail: Run | null;
  inspectorTab: "inspect" | "history";

  bootstrap: () => Promise<void>;
  selectWorkflow: (id: number) => Promise<void>;
  setNodes: (n: Node<AgentNodeData>[]) => void;
  setEdges: (e: Edge[]) => void;
  selectNode: (id: string | null) => void;
  updateNodeConfig: (id: string, patch: Record<string, any>) => void;
  updateNodeLabel: (id: string, label: string) => void;
  addNodeOfType: (type: string, position: { x: number; y: number }) => void;
  removeNode: (id: string) => void;
  save: () => Promise<void>;
  runCurrent: () => Promise<void>;
  newWorkflow: () => Promise<void>;
  setInspectorTab: (tab: "inspect" | "history") => void;
  refreshRuns: () => Promise<void>;
  loadRunDetail: (rid: number) => Promise<void>;
};

function graphToFlow(w: Workflow, types: NodeType[]): { nodes: Node<AgentNodeData>[]; edges: Edge[] } {
  const byType = Object.fromEntries(types.map((t) => [t.type, t]));
  const nodes: Node<AgentNodeData>[] = w.graph.nodes.map((n) => ({
    id: n.id,
    type: "agent",
    position: n.position,
    data: {
      label: n.label || byType[n.type]?.title || n.type,
      type: n.type,
      config: n.config || {},
    },
  }));
  const edges: Edge[] = w.graph.edges.map((e) => ({
    id: e.id,
    source: e.source,
    target: e.target,
    sourceHandle: e.source_handle ?? undefined,
    targetHandle: e.target_handle ?? undefined,
  }));
  return { nodes, edges };
}

function flowToGraph(nodes: Node<AgentNodeData>[], edges: Edge[]) {
  return {
    nodes: nodes.map((n) => ({
      id: n.id,
      type: n.data.type,
      position: { x: n.position.x, y: n.position.y },
      config: n.data.config,
      label: n.data.label,
    })),
    edges: edges.map((e) => ({
      id: e.id,
      source: e.source,
      target: e.target,
      source_handle: e.sourceHandle ?? null,
      target_handle: e.targetHandle ?? null,
    })),
  };
}

export const useStore = create<State>((set, get) => ({
  nodeTypes: [],
  workflows: [],
  currentId: null,
  nodes: [],
  edges: [],
  selectedNodeId: null,
  run: null,
  logs: [],
  ws: null,

  runs: [],
  runDetail: null,
  inspectorTab: "inspect",

  async bootstrap() {
    const [types, workflows] = await Promise.all([api.nodeTypes(), api.listWorkflows()]);
    set({ nodeTypes: types, workflows });
    if (workflows.length > 0) await get().selectWorkflow(workflows[0].id);
  },

  async selectWorkflow(id) {
    const w = await api.getWorkflow(id);
    const { nodes, edges } = graphToFlow(w, get().nodeTypes);
    get().ws?.close();
    set({
      currentId: id,
      nodes,
      edges,
      selectedNodeId: null,
      run: null,
      logs: [],
      ws: null,
      runs: [],
      runDetail: null,
    });
    get().refreshRuns();
  },

  setInspectorTab(tab) { set({ inspectorTab: tab }); },

  async refreshRuns() {
    const id = get().currentId;
    if (id == null) return;
    const runs = await api.listRuns(id);
    set({ runs });
  },

  async loadRunDetail(rid) {
    const r = await api.getRun(rid);
    set({ runDetail: r, inspectorTab: "history" });
  },

  setNodes(n) { set({ nodes: n }); },
  setEdges(e) { set({ edges: e }); },
  selectNode(id) { set({ selectedNodeId: id }); },

  updateNodeConfig(id, patch) {
    set({
      nodes: get().nodes.map((n) =>
        n.id === id ? { ...n, data: { ...n.data, config: { ...n.data.config, ...patch } } } : n,
      ),
    });
  },
  updateNodeLabel(id, label) {
    set({
      nodes: get().nodes.map((n) =>
        n.id === id ? { ...n, data: { ...n.data, label } } : n,
      ),
    });
  },

  addNodeOfType(type, position) {
    const meta = get().nodeTypes.find((t) => t.type === type);
    if (!meta) return;
    const id = `n_${Math.random().toString(36).slice(2, 8)}`;
    const defaults: Record<string, any> = {};
    for (const [k, v] of Object.entries(meta.config_schema.properties || {})) {
      if ((v as any).default !== undefined) defaults[k] = (v as any).default;
    }
    const node: Node<AgentNodeData> = {
      id,
      type: "agent",
      position,
      data: { label: meta.title, type, config: defaults },
    };
    set({ nodes: [...get().nodes, node] });
  },

  removeNode(id) {
    set({
      nodes: get().nodes.filter((n) => n.id !== id),
      edges: get().edges.filter((e) => e.source !== id && e.target !== id),
      selectedNodeId: get().selectedNodeId === id ? null : get().selectedNodeId,
    });
  },

  async save() {
    const id = get().currentId;
    if (id == null) return;
    const graph = flowToGraph(get().nodes, get().edges);
    await api.updateWorkflow(id, { graph });
  },

  async runCurrent() {
    const id = get().currentId;
    if (id == null) return;
    await get().save();
    set({
      logs: [],
      nodes: get().nodes.map((n) => ({ ...n, data: { ...n.data, status: undefined } })),
    });
    const run = await api.runWorkflow(id);
    set({ run });

    const ws = openRunStream(run.id, (ev) => {
      const ts = Date.now();
      if (ev.event === "node_started") {
        set({
          nodes: get().nodes.map((n) =>
            n.id === ev.node_id ? { ...n, data: { ...n.data, status: "running" } } : n,
          ),
          logs: [...get().logs, { nodeId: ev.node_id, status: "started", payload: ev.input, ts }],
        });
      } else if (ev.event === "node_finished") {
        set({
          nodes: get().nodes.map((n) =>
            n.id === ev.node_id ? { ...n, data: { ...n.data, status: ev.status } } : n,
          ),
          logs: [
            ...get().logs,
            { nodeId: ev.node_id, status: ev.status, payload: ev.output ?? ev.error, ts },
          ],
        });
      } else if (ev.event === "run_finished" || ev.event === "run_failed") {
        api.getRun(run.id).then((r) => {
          set({ run: r });
          get().refreshRuns();
        });
      }
    });
    set({ ws });
  },

  async newWorkflow() {
    const w = await api.createWorkflow({
      name: "Untitled workflow",
      description: "",
      graph: { nodes: [], edges: [] },
    });
    const list = await api.listWorkflows();
    set({ workflows: list });
    await get().selectWorkflow(w.id);
  },
}));
