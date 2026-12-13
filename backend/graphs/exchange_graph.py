
from langgraph.graph import StateGraph, START, END

from backend.graphs.states import ExchangeState


def validate_exchange(state: ExchangeState):
    required = [
        "order_code",
        "phone",
        "original_variant_id",
        "replacement_variant_id",
        "replacement_store_id",
        "quantity"
    ]

    missing = [
        field for field in required
        if state.get(field) is None
    ]

    if missing:
        return {
            "result": {
                "status": "NEEDS_INFORMATION",
                "missing": missing
            }
        }

    return {
        "result": {
            "status": "VALIDATION_READY"
        }
    }


def build_exchange_graph():
    graph = StateGraph(ExchangeState)

    graph.add_node("validate_exchange", validate_exchange)

    graph.add_edge(START, "validate_exchange")
    graph.add_edge("validate_exchange", END)

    return graph.compile()


exchange_graph = build_exchange_graph()
