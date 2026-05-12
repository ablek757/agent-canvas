import { Handle, Position, type Node, type NodeProps } from "@xyflow/react";
import { useStore, type AgentNodeData } from "../store/useStore";

type AgentFlowNode = Node<AgentNodeData, "agent">;

export function AgentNode({ data, id }: NodeProps<AgentFlowNode>) {
  const meta = useStore((s) => s.nodeTypes.find((t) => t.type === data.type));
  const inputs = meta?.inputs ?? [];
  const outputs = meta?.outputs ?? [];
  const badge = data.status ? data.status : "idle";

  return (
    <div className="agent-node">
      {inputs.length === 0 ? null : (
        inputs.map((p, i) => (
          <Handle
            key={`in-${p.name}`}
            type="target"
            position={Position.Left}
            id={p.name}
            style={handleOffset(i, inputs.length)}
          />
        ))
      )}

      <div className="title">
        <span>{data.label}</span>
        <span className={`badge ${data.status ?? ""}`}>{badge}</span>
      </div>
      <div className="type">{data.type}</div>

      {outputs.length > 1 && (
        <div className="ports">
          {outputs.map((p) => (
            <span key={p.name} className="port-label">{p.name}</span>
          ))}
        </div>
      )}

      {outputs.length === 0 ? null : outputs.length === 1 ? (
        <Handle type="source" position={Position.Right} id={outputs[0].name} />
      ) : (
        outputs.map((p, i) => (
          <Handle
            key={`out-${p.name}`}
            type="source"
            position={Position.Right}
            id={p.name}
            style={handleOffset(i, outputs.length)}
          />
        ))
      )}
    </div>
  );
}

function handleOffset(i: number, n: number): React.CSSProperties {
  if (n <= 1) return {};
  // Distribute handles vertically across the node body.
  const top = `${((i + 1) / (n + 1)) * 100}%`;
  return { top };
}
