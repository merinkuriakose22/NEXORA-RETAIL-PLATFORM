
from langgraph.graph import StateGraph, START, END

from backend.graphs.states import SupervisorState
from backend.graphs.inventory_graph import inventory_graph
from backend.graphs.exchange_graph import exchange_graph
from backend.graphs.pickup_graph import pickup_graph

# Fourth agent
from backend.graphs.shipment_graph import shipment_graph


def classify_intent(state: SupervisorState):
    message = state.get("message", "").lower()

    # Shipment verification
    if any(word in message for word in [
        "shipment",
        "supplier delivery",
        "purchase order",
        "incoming stock",
        "received package",
        "verify delivery",
        "verify shipment",
        "supplier shipment",
        "stock received",
        "goods received",
        "delivery received"
    ]):
        intent = "shipment"

    elif any(word in message for word in [
        "exchange",
        "replace",
        "change size",
        "change colour",
        "change color"
    ]):
        intent = "exchange"

    elif any(word in message for word in [
        "curbside",
        "pickup",
        "i am here",
        "i'm here",
        "parking bay"
    ]):
        intent = "pickup"

    else:
        intent = "inventory"

    return {"intent": intent}


def route_intent(state: SupervisorState):
    return state["intent"]


def run_inventory(state: SupervisorState):
    result = inventory_graph.invoke({
        "message": state["message"],
        "phone": state.get("phone")
    })

    return {"response": result}


def run_exchange(state: SupervisorState):
    result = exchange_graph.invoke({
        "message": state["message"],
        "phone": state.get("phone")
    })

    return {"response": result}


def run_pickup(state: SupervisorState):
    result = pickup_graph.invoke({
        "message": state["message"],
        "phone": state.get("phone")
    })

    return {"response": result}


def run_shipment(state: SupervisorState):
    result = shipment_graph.invoke({
        "message": state["message"],
        "phone": state.get("phone")
    })

    return {"response": result}


def build_supervisor_graph():

    graph = StateGraph(SupervisorState)

    graph.add_node("classify", classify_intent)

    graph.add_node("inventory", run_inventory)
    graph.add_node("exchange", run_exchange)
    graph.add_node("pickup", run_pickup)

    # Fourth agent
    graph.add_node("shipment", run_shipment)

    graph.add_edge(START, "classify")

    graph.add_conditional_edges(
        "classify",
        route_intent,
        {
            "inventory": "inventory",
            "exchange": "exchange",
            "pickup": "pickup",
            "shipment": "shipment"
        }
    )

    graph.add_edge("inventory", END)
    graph.add_edge("exchange", END)
    graph.add_edge("pickup", END)
    graph.add_edge("shipment", END)

    return graph.compile()


supervisor_graph = build_supervisor_graph()
