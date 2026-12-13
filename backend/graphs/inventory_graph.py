
from langgraph.graph import StateGraph, START, END

from backend.graphs.states import InventoryState
from backend.database import SessionLocal
from backend.inventory_service import search_inventory


def understand_request(state: InventoryState):
    message = state.get("message", "")

    return {
        "message": message,
        "product_query": state.get("product_query") or message
    }


def find_inventory(state: InventoryState):
    product_query = state.get("product_query", "")

    if not product_query.strip():
        return {
            "result": {
                "status": "INVALID_QUERY",
                "matches": []
            }
        }

    db = SessionLocal()

    try:
        result = search_inventory(db, product_query)
        return {"result": result}

    except Exception as exc:
        print(f"Inventory lookup error: {exc}")

        return {
            "result": {
                "status": "DATABASE_ERROR",
                "error": str(exc),
                "matches": []
            }
        }

    finally:
        db.close()


def build_inventory_graph():
    graph = StateGraph(InventoryState)

    graph.add_node("understand", understand_request)
    graph.add_node("find_inventory", find_inventory)

    graph.add_edge(START, "understand")
    graph.add_edge("understand", "find_inventory")
    graph.add_edge("find_inventory", END)

    return graph.compile()


inventory_graph = build_inventory_graph()
