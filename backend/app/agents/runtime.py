"""
Agent runtime — LangGraph ReAct agent backed by Groq LLMs.
Each agent runs as a LangGraph graph: LLM → tool calls → LLM loop.
"""
import logging
from typing import Any, Dict, List, Optional, AsyncIterator
from datetime import datetime

from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, BaseMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from typing_extensions import TypedDict, Annotated

from app.agents.tools import get_tools_for_agent
from app.core.config import settings

logger = logging.getLogger(__name__)

# Cost estimates per 1M tokens for Groq models
GROQ_PRICING = {
    "llama3-8b-8192":      {"input": 0.05,  "output": 0.08},
    "llama3-70b-8192":     {"input": 0.59,  "output": 0.79},
    "mixtral-8x7b-32768":  {"input": 0.24,  "output": 0.24},
    "gemma-7b-it":         {"input": 0.07,  "output": 0.07},
    "llama-3.1-8b-instant":{"input": 0.05,  "output": 0.08},
    "llama-3.3-70b-versatile": {"input": 0.59, "output": 0.79},
}


class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]
    agent_id: str
    iteration: int
    max_iterations: int
    total_tokens: int
    prompt_tokens: int
    completion_tokens: int
    logs: List[dict]


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    pricing = GROQ_PRICING.get(model, {"input": 0.1, "output": 0.1})
    return (prompt_tokens * pricing["input"] + completion_tokens * pricing["output"]) / 1_000_000


def build_agent_graph(
    agent_config: Dict[str, Any],
    extra_context: Optional[str] = None,
):
    """
    Build a LangGraph ReAct graph for a single agent.
    Returns a compiled graph ready to invoke.
    """
    model_name = agent_config.get("model", "llama3-8b-8192")
    temperature = agent_config.get("temperature", 0.7)
    max_tokens = agent_config.get("max_tokens_per_run", 4000)
    tool_names = agent_config.get("tools", [])
    system_prompt = agent_config.get("system_prompt", "You are a helpful AI assistant.")
    max_iterations = agent_config.get("max_iterations", 10)
    memory_enabled = agent_config.get("memory_enabled", True)
    memory_store = agent_config.get("memory_store", {})

    # Build system prompt with memory context
    full_system = system_prompt
    if extra_context:
        full_system += f"\n\nAdditional context:\n{extra_context}"
    if memory_enabled and memory_store.get("memories"):
        memories_text = "\n".join(f"- {m}" for m in memory_store["memories"][-10:])
        full_system += f"\n\nYour memories from previous interactions:\n{memories_text}"

    # Groq LLM
    llm = ChatGroq(
        api_key=settings.GROQ_API_KEY,
        model=model_name,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    tools = get_tools_for_agent(tool_names)
    if tools:
        llm_with_tools = llm.bind_tools(tools)
    else:
        llm_with_tools = llm

    # ── Graph nodes ──────────────────────────────────────────────────────────

    def call_model(state: AgentState) -> AgentState:
        """LLM node — calls Groq with current message history."""
        if state["iteration"] >= state["max_iterations"]:
            logger.warning(f"Agent {state['agent_id']} hit max iterations")
            return state

        msgs = [SystemMessage(content=full_system)] + list(state["messages"])
        response = llm_with_tools.invoke(msgs)

        # Token tracking
        usage = getattr(response, "usage_metadata", None) or {}
        prompt_t = usage.get("input_tokens", 0) if usage else 0
        compl_t = usage.get("output_tokens", 0) if usage else 0

        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "type": "llm_response",
            "agent_id": state["agent_id"],
            "content": response.content[:300] if response.content else "",
            "tokens": {"prompt": prompt_t, "completion": compl_t},
        }

        return {
            "messages": [response],
            "iteration": state["iteration"] + 1,
            "prompt_tokens": state["prompt_tokens"] + prompt_t,
            "completion_tokens": state["completion_tokens"] + compl_t,
            "total_tokens": state["total_tokens"] + prompt_t + compl_t,
            "logs": state["logs"] + [log_entry],
        }

    def should_continue(state: AgentState) -> str:
        """Route: if last message has tool calls → run tools; else → end."""
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            return "tools"
        return END

    # ── Build graph ──────────────────────────────────────────────────────────
    graph = StateGraph(AgentState)
    graph.add_node("agent", call_model)

    if tools:
        tool_node = ToolNode(tools)
        graph.add_node("tools", tool_node)
        graph.set_entry_point("agent")
        graph.add_conditional_edges("agent", should_continue)
        graph.add_edge("tools", "agent")
    else:
        graph.set_entry_point("agent")
        graph.add_edge("agent", END)

    return graph.compile()


async def run_agent(
    agent_config: Dict[str, Any],
    user_message: str,
    history: Optional[List[Dict]] = None,
    extra_context: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Run an agent synchronously and return the result dict.
    """
    graph = build_agent_graph(agent_config, extra_context)

    # Build message history
    messages: List[BaseMessage] = []
    for h in (history or []):
        if h["role"] == "user":
            messages.append(HumanMessage(content=h["content"]))
        elif h["role"] == "assistant":
            messages.append(AIMessage(content=h["content"]))

    messages.append(HumanMessage(content=user_message))

    initial_state: AgentState = {
        "messages": messages,
        "agent_id": agent_config.get("id", "unknown"),
        "iteration": 0,
        "max_iterations": agent_config.get("max_iterations", 10),
        "total_tokens": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "logs": [],
    }

    try:
        result = await graph.ainvoke(initial_state)
        last_msg = result["messages"][-1]
        response_text = last_msg.content if hasattr(last_msg, "content") else str(last_msg)

        cost = estimate_cost(
            agent_config.get("model", "llama3-8b-8192"),
            result["prompt_tokens"],
            result["completion_tokens"],
        )

        return {
            "success": True,
            "response": response_text,
            "logs": result["logs"],
            "tokens": {
                "total": result["total_tokens"],
                "prompt": result["prompt_tokens"],
                "completion": result["completion_tokens"],
            },
            "cost_usd": cost,
            "iterations": result["iteration"],
        }
    except Exception as e:
        logger.exception(f"Agent run failed: {e}")
        return {
            "success": False,
            "response": f"Agent error: {str(e)}",
            "logs": [],
            "tokens": {"total": 0, "prompt": 0, "completion": 0},
            "cost_usd": 0.0,
            "iterations": 0,
        }
