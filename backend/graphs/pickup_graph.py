
from langgraph.graph import StateGraph, START, END

from backend.graphs.states import PickupState


def register_arrival(state: PickupState):
    return {
        "result": {
            "status": "ARRIVAL_REGISTERED",
            "order_code": state["order_code"],
            "parking_bay": state["parking_bay"]
        }
    }


def verify_order_items(state: PickupState):
    expected = state.get("expected_items", [])
    scanned = state.get("scanned_items", [])

    expected_map = {}

    for item in expected:
        key = (item["sku"], item["variant_id"])

        expected_map[key] = (
            expected_map.get(key, 0)
            + item["quantity"]
        )

    scanned_map = {}

    for item in scanned:
        key = (item["sku"], item["variant_id"])

        scanned_map[key] = (
            scanned_map.get(key, 0)
            + item["quantity"]
        )

    if expected_map != scanned_map:
        return {
            "result": {
                "status": "MISMATCH",
                "message": "Incorrect order. Handoff blocked."
            }
        }

    return {
        "result": {
            "status": "VERIFIED",
            "message": "All scanned items match the order."
        }
    }


def build_pickup_graph():
    graph = StateGraph(PickupState)

    graph.add_node("arrival", register_arrival)
    graph.add_node("verify_items", verify_order_items)

    graph.add_edge(START, "arrival")
    graph.add_edge("arrival", "verify_items")
    graph.add_edge("verify_items", END)

    return graph.compile()


pickup_graph = build_pickup_graph()
