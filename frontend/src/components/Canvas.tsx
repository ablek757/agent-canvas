import { useCallback, useMemo, useRef } from "react";
import {
  Background,
  Controls,
  MiniMap,
  ReactFlow,
  ReactFlowProvider,
  addEdge,
  applyEdgeChanges,
  applyNodeChanges,
  type Connection,
  type Edge,
  type EdgeChange,
  type Node,
  type NodeChange,
  type NodeTypes,
  useReactFlow,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { AgentNode } from "../nodes/AgentNode";
import { useStore, type AgentNodeData } from "../store/useStore";

const nodeTypes: NodeTypes = { agent: AgentNode as unknown as NodeTypes[string] };

function CanvasInner() {
  const { nodes, edges, setNodes, setEdges, selectNode, addNodeOfType } = useStore();
  const wrapperRef = useRef<HTMLDivElement>(null);
  const rf = useReactFlow();

  const onNodesChange = useCallback(
    (changes: NodeChange[]) => setNodes(applyNodeChanges(changes, nodes) as Node<AgentNodeData>[]),
    [nodes, setNodes],
  );
  const onEdgesChange = useCallback(
    (changes: EdgeChange[]) => setEdges(applyEdgeChanges(changes, edges)),
    [edges, setEdges],
  );
  const onConnect = useCallback(
    (params: Connection) => setEdges(addEdge({ ...params, id: `e_${Math.random().toString(36).slice(2, 8)}` }, edges) as Edge[]),
    [edges, setEdges],
  );

  const onDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
  }, []);

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      const type = e.dataTransfer.getData("application/agent-canvas-type");
      if (!type) return;
      const position = rf.screenToFlowPosition({ x: e.clientX, y: e.clientY });
      addNodeOfType(type, position);
    },
    [rf, addNodeOfType],
  );

  const memoNodeTypes = useMemo(() => nodeTypes, []);

  return (
    <div ref={wrapperRef} className="canvas-wrap" onDragOver={onDragOver} onDrop={onDrop}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onNodeClick={(_, n) => selectNode(n.id)}
        onPaneClick={() => selectNode(null)}
        nodeTypes={memoNodeTypes}
        fitView
      >
        <Background gap={20} color="#252b38" />
        <MiniMap pannable zoomable style={{ background: "#161a22" }} />
        <Controls />
      </ReactFlow>
    </div>
  );
}

export function Canvas() {
  return (
    <ReactFlowProvider>
      <CanvasInner />
    </ReactFlowProvider>
  );
}
