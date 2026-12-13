
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.api_routes import router as retail_router
from backend.auth_routes import router as auth_router
from backend.prepack_routes import router as prepack_router
from backend.shipment_routes import router as shipment_router

from backend.integrations import (
    initialize_integrations,
    shutdown_integrations,
    redis_client,
    mongo_client,
    kafka_producer,
)

try:
    from backend.graphs.supervisor_graph import supervisor_graph
except ImportError:
    supervisor_graph = None


# ============================================================
# APPLICATION LIFESPAN
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Initialize shared integrations when the API starts.
    Close integrations when the API shuts down.
    """

    await initialize_integrations()

    try:
        yield
    finally:
        await shutdown_integrations()


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="NEXORA - Agentic Retail Platform",
    version="1.2.0",
    description=(
        "Agentic retail platform providing inventory management, "
        "reservations, customer pickup, exchanges, shipment, "
        "pre-pack verification, authentication and supervisor "
        "agent orchestration."
    ),
    lifespan=lifespan,
)


# ============================================================
# CORS CONFIGURATION
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Development only. Restrict in production.
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# ROUTER REGISTRATION
# ============================================================

app.include_router(retail_router)
app.include_router(shipment_router)
app.include_router(prepack_router)
app.include_router(auth_router)


# ============================================================
# REQUEST SCHEMAS
# ============================================================

class AgentChatRequest(BaseModel):
    session_id: str | None = Field(
        default=None,
        max_length=100,
    )

    message: str = Field(
        min_length=1,
        max_length=3000,
    )

    phone: str | None = Field(
        default=None,
        max_length=30,
    )

    mobile_number: str | None = Field(
        default=None,
        max_length=30,
    )

    verification_token: str | None = Field(
        default=None,
        max_length=500,
    )


# ============================================================
# ROOT ENDPOINT
# ============================================================

@app.get("/")
def root():
    return {
        "application": "NEXORA Agentic Retail Platform",
        "version": "1.2.0",
        "status": "running",
        "docs": "/docs",
        "health": "/health",
    }


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health():
    """
    Return application and integration status.

    This checks whether integration clients have been
    initialized. It does not independently verify that
    every external service is reachable.
    """

    return {
        "status": "running",
        "application": "NEXORA Agentic Retail Platform",
        "version": "1.2.0",
        "integrations": {
            "redis": redis_client is not None,
            "mongodb": mongo_client is not None,
            "kafka": kafka_producer is not None,
        },
        "agents": {
            "supervisor": supervisor_graph is not None,
        },
    }


# ============================================================
# SUPERVISOR AGENT CHAT
# ============================================================

@app.post("/api/agent/chat")
def agent_chat(data: AgentChatRequest):
    """
    Send a customer or staff message to the supervisor agent.

    The supervisor graph determines the intent and delegates
    the request to the appropriate agent.
    """

    if supervisor_graph is None:
        raise HTTPException(
            status_code=503,
            detail="Supervisor agent dependencies are not installed.",
        )

    message = data.message.strip()

    if not message:
        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty.",
        )

    phone = data.mobile_number or data.phone

    try:
        result = supervisor_graph.invoke(
            {
                "message": message,
                "phone": phone,
            }
        )

        if not isinstance(result, dict):
            result = {
                "result": str(result),
            }

        return {
            "session_id": data.session_id or "default",
            "intent": result.get("intent", "unknown"),
            "response": result.get(
                "response",
                result,
            ),
            "workflow_status": result.get(
                "workflow_status",
                "completed",
            ),
            "requires_human_action": result.get(
                "requires_human_action",
                False,
            ),
            "data": result,
        }

    except HTTPException:
        raise

    except Exception as exc:
        # Log the actual exception server-side in production.
        raise HTTPException(
            status_code=500,
            detail="Agent request failed.",
        ) from exc


# ============================================================
# APPLICATION INFORMATION
# ============================================================

@app.get("/api/system/info")
def system_info():
    """
    Basic information about registered platform components.
    """

    return {
        "application": "NEXORA",
        "version": "1.2.0",
        "platform": "Agentic Retail",
        "modules": [
            "Authentication",
            "Inventory",
            "Reservations",
            "Pickup",
            "Exchange",
            "Shipment",
            "Pre-Pack Verification",
            "Supervisor Agent",
        ],
        "agents": [
            "Inventory Agent",
            "Pickup Agent",
            "Exchange Agent",
            "Shipment Agent",
        ],
        "human_approval": True,
    }
