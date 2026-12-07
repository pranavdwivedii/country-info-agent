"""LangGraph orchestration for country question answering."""
from langgraph.graph import END, START, StateGraph
from app.agent.state import AgentState
from app.agent.nodes import intent_node, validation_node, retrieval_node, synthesis_node

def _route_valid(state: AgentState) -> str:
    return "retrieve" if state.get("valid") else "finish"

def _route_retrieval(state: AgentState) -> str:
    return "synthesize"

builder = StateGraph(AgentState)
builder.add_node("intent", intent_node)
builder.add_node("validate", validation_node)
builder.add_node("retrieve", retrieval_node)
builder.add_node("synthesize", synthesis_node)
builder.add_edge(START, "intent")
builder.add_edge("intent", "validate")
builder.add_conditional_edges("validate", _route_valid, {"retrieve": "retrieve", "finish": END})
builder.add_conditional_edges("retrieve", _route_retrieval, {"synthesize": "synthesize"})
builder.add_edge("synthesize", END)
country_graph = builder.compile()
