"""LangGraph state machine wiring classify -> retrieve -> cite."""
from langgraph.graph import END, StateGraph

from agent.nodes import AgentState, cite_node, classify_node, retrieve_node


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("classify", classify_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("cite", cite_node)

    graph.set_entry_point("classify")
    graph.add_edge("classify", "retrieve")
    graph.add_edge("retrieve", "cite")
    graph.add_edge("cite", END)

    return graph.compile()


def ask(question: str) -> AgentState:
    app = build_graph()
    return app.invoke({"question": question})


if __name__ == "__main__":
    import sys

    q = sys.argv[1] if len(sys.argv) > 1 else "What is a high-risk AI system?"
    result = ask(q)
    print(result["answer"])
