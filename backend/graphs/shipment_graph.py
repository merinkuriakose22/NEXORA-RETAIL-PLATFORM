
from langgraph.graph import StateGraph, START, END

from backend.graphs.states import ShipmentState


def explain_shipment_workflow(state: ShipmentState):
    return {
        "result": {
            "status": "SHIPMENT_WORKFLOW",
            "message": (
                "Shipment operations use the shipment API. "
                "Create a purchase order, register the shipment, "
                "verify it, then explicitly receive it. "
                "Verification alone never changes inventory."
            ),
            "operations": [
                "POST /api/suppliers",
                "POST /api/purchase-orders",
                "POST /api/shipments",
                "POST /api/shipments/{shipment_id}/verify",
                "POST /api/shipments/{shipment_id}/receive",
            ],
        }
    }


def build_shipment_graph():
    graph = StateGraph(ShipmentState)
    graph.add_node("explain", explain_shipment_workflow)
    graph.add_edge(START, "explain")
    graph.add_edge("explain", END)
    return graph.compile()


shipment_graph = build_shipment_graph()
