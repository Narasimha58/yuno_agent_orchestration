"""
Workflow executor — runs a multi-agent workflow defined as a graph.
Agents communicate asynchronously via a shared message queue.
Each node in the workflow graph is an agent; edges define message routing.
"""
import asyncio
import logging
from typing import Any, Dict, List, Optional
from datetime import datetime

from app.agents.runtime import run_agent
from app.core.ws_manager import ws_manager

logger = logging.getLogger(__name__)


async def execute_workflow(
    workflow: Dict[str, Any],
    agents_map: Dict[str, Dict[str, Any]],  # agent_id -> agent_config
    initial_input: str,
    execution_id: str,
    on_message: Optional[Any] = None,  # async callback(msg_dict)
) -> Dict[str, Any]:
    """
    Execute a workflow graph.

    Traverses workflow.nodes in topological order (respecting edges).
    Each node runs its assigned agent with the output of predecessor nodes.
    Supports:
      - Sequential chains (A → B → C)
      - Parallel fan-out (A → B, A → C)
      - Fan-in merge (B + C → D)
      - Conditional edges (edge.condition evaluated against previous output)
    """
    nodes = {n["id"]: n for n in workflow.get("nodes", [])}
    edges = workflow.get("edges", [])

    # Build adjacency
    out_edges: Dict[str, List[Dict]] = {nid: [] for nid in nodes}
    in_edges: Dict[str, List[Dict]] = {nid: [] for nid in nodes}
    for e in edges:
        out_edges[e["source"]].append(e)
        in_edges[e["target"]].append(e)

    # Topological sort
    def topo_sort():
        visited, order = set(), []
        def dfs(nid):
            if nid in visited:
                return
            visited.add(nid)
            for e in out_edges.get(nid, []):
                dfs(e["target"])
            order.append(nid)
        for nid in nodes:
            dfs(nid)
        return list(reversed(order))

    order = topo_sort()

    # Node results cache
    node_outputs: Dict[str, str] = {}
    all_logs: List[dict] = []
    total_tokens = 0
    total_cost = 0.0

    async def _broadcast(event: str, data: dict):
        await ws_manager.broadcast(event, {"execution_id": execution_id, **data})
        await ws_manager.send_to_execution(execution_id, event, data)

    await _broadcast("execution_started", {"workflow_id": workflow.get("id"), "timestamp": datetime.utcnow().isoformat()})

    # Execute nodes in order
    for node_id in order:
        node = nodes[node_id]
        agent_id = node.get("agent_id")

        if not agent_id or agent_id not in agents_map:
            logger.warning(f"Skipping node {node_id}: agent {agent_id} not found")
            continue

        agent_config = agents_map[agent_id]

        # Gather inputs from predecessors
        predecessor_outputs = []
        for e in in_edges.get(node_id, []):
            src_output = node_outputs.get(e["source"], "")
            # Check edge condition
            condition = e.get("condition", "")
            if condition and condition.strip():
                # Simple keyword condition: "contains:error" or "equals:done"
                if condition.startswith("contains:"):
                    keyword = condition.split(":", 1)[1]
                    if keyword.lower() not in src_output.lower():
                        continue  # skip this edge
                elif condition.startswith("not_contains:"):
                    keyword = condition.split(":", 1)[1]
                    if keyword.lower() in src_output.lower():
                        continue
            predecessor_outputs.append(src_output)

        if predecessor_outputs:
            context_for_agent = "\n\n---\n\n".join(predecessor_outputs)
            user_message = f"Previous agents provided:\n{context_for_agent}\n\nYour task: {node.get('task', initial_input)}"
        else:
            user_message = node.get("task", initial_input) or initial_input

        await _broadcast("node_started", {
            "node_id": node_id,
            "agent_id": agent_id,
            "agent_name": agent_config.get("name", "Agent"),
            "message": user_message[:200],
            "timestamp": datetime.utcnow().isoformat(),
        })

        # Persist inter-agent message
        if on_message:
            await on_message({
                "execution_id": execution_id,
                "sender_id": "workflow_engine",
                "sender_name": "Workflow Engine",
                "sender_type": "system",
                "recipient_id": agent_id,
                "recipient_name": agent_config.get("name", "Agent"),
                "content": user_message,
                "message_type": "task",
                "channel": "internal",
            })

        # Run the agent
        result = await run_agent(
            agent_config=agent_config,
            user_message=user_message,
        )

        node_outputs[node_id] = result["response"]
        all_logs.extend(result.get("logs", []))
        total_tokens += result["tokens"]["total"]
        total_cost += result["cost_usd"]

        # Persist agent response
        if on_message:
            await on_message({
                "execution_id": execution_id,
                "sender_id": agent_id,
                "sender_name": agent_config.get("name", "Agent"),
                "sender_type": "agent",
                "recipient_id": "workflow_engine",
                "recipient_name": "Workflow Engine",
                "content": result["response"],
                "message_type": "text",
                "channel": "internal",
                "extra_data": {
                    "tokens": result["tokens"],
                    "cost": result["cost_usd"],
                    "success": result["success"],
                },
            })

        await _broadcast("node_completed", {
            "node_id": node_id,
            "agent_id": agent_id,
            "agent_name": agent_config.get("name", "Agent"),
            "response": result["response"][:500],
            "tokens": result["tokens"],
            "cost_usd": result["cost_usd"],
            "success": result["success"],
            "timestamp": datetime.utcnow().isoformat(),
        })

        if not result["success"]:
            logger.error(f"Node {node_id} failed: {result['response']}")

    # Final output is the last node's output
    final_node_id = order[-1] if order else None
    final_output = node_outputs.get(final_node_id, "") if final_node_id else ""

    await _broadcast("execution_completed", {
        "final_output": final_output[:1000],
        "total_tokens": total_tokens,
        "total_cost_usd": total_cost,
        "timestamp": datetime.utcnow().isoformat(),
    })

    return {
        "success": True,
        "final_output": final_output,
        "node_outputs": node_outputs,
        "logs": all_logs,
        "total_tokens": total_tokens,
        "total_cost_usd": total_cost,
    }
