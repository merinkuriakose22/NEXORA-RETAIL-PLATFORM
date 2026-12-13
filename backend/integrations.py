
from __future__ import annotations

import logging
from contextlib import suppress
from typing import Any

try:
    from redis.asyncio import Redis
except ImportError:  # Optional at import time; OTP reports unavailable until installed.
    Redis = None

try:
    from motor.motor_asyncio import AsyncIOMotorClient
except ImportError:  # MongoDB is optional for the retail transaction path.
    AsyncIOMotorClient = None

from backend.config import settings

logger = logging.getLogger(__name__)


# ============================================================
# INTEGRATION CLIENTS
# ============================================================

redis_client: Any | None = None

mongo_client: Any | None = None

mongo_database: Any | None = None

kafka_producer: Any | None = None

mcp_session: Any | None = None
mcp_exit_stack: Any | None = None

groq_client: Any | None = None


# ============================================================
# GROQ
# ============================================================

def get_groq_client():
    """Initialize Groq client only when an API key is configured."""

    global groq_client

    if not settings.groq_api_key:
        logger.warning("Groq API key is not configured.")
        return None

    if groq_client is None:
        try:
            from groq import Groq

            groq_client = Groq(
                api_key=settings.groq_api_key
            )

        except Exception:
            logger.exception("Groq initialization failed.")
            return None

    return groq_client


async def ask_groq(
    prompt: str,
    system_prompt: str = "You are a helpful retail shopping assistant.",
) -> str:
    """Send a prompt to Groq."""

    client = get_groq_client()

    if client is None:
        raise RuntimeError("Groq is unavailable.")

    response = await __import__("asyncio").to_thread(
        client.chat.completions.create,
        model=settings.groq_model,
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.2,
    )

    return response.choices[0].message.content or ""


# ============================================================
# REDIS
# ============================================================

async def connect_redis() -> None:
    """Connect to Redis."""

    global redis_client

    if not settings.redis_url or Redis is None:
        logger.warning("Redis URL is not configured or redis package is unavailable.")
        return

    try:
        redis_client = Redis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=3,
            socket_timeout=3,
        )

        await redis_client.ping()

        logger.info("Redis connected successfully.")

    except Exception:
        logger.exception("Redis connection failed.")

        if redis_client is not None:
            with suppress(Exception):
                await redis_client.aclose()

        redis_client = None


# ============================================================
# MONGODB
# ============================================================

async def connect_mongodb() -> None:
    """Connect to MongoDB."""

    global mongo_client, mongo_database

    if not settings.mongodb_url or AsyncIOMotorClient is None:
        logger.warning("MongoDB URL is not configured or motor package is unavailable.")
        return

    try:
        mongo_client = AsyncIOMotorClient(
            settings.mongodb_url,
            serverSelectionTimeoutMS=3000,
        )

        await mongo_client.admin.command("ping")

        mongo_database = mongo_client[
            settings.mongodb_database
        ]

        logger.info("MongoDB connected successfully.")

    except Exception:
        logger.exception("MongoDB connection failed.")

        if mongo_client is not None:
            with suppress(Exception):
                mongo_client.close()

        mongo_client = None
        mongo_database = None


# ============================================================
# KAFKA
# ============================================================

async def connect_kafka() -> None:
    """Connect to Kafka only when explicitly enabled."""

    global kafka_producer

    if not settings.kafka_enabled:
        logger.info("Kafka is disabled.")
        return

    if not settings.kafka_bootstrap_servers:
        logger.warning(
            "Kafka is enabled but bootstrap servers are missing."
        )
        return

    try:
        from aiokafka import AIOKafkaProducer

        kafka_producer = AIOKafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_serializer=lambda value: __import__("json").dumps(
                value
            ).encode("utf-8"),
        )

        await kafka_producer.start()

        logger.info("Kafka connected successfully.")

    except Exception:
        logger.exception("Kafka connection failed.")

        if kafka_producer is not None:
            with suppress(Exception):
                await kafka_producer.stop()

        kafka_producer = None


# ============================================================
# MCP
# ============================================================

async def connect_mcp() -> None:
    """Connect to an optional MCP server."""

    global mcp_session, mcp_exit_stack

    if not settings.mcp_server_command:
        logger.info("MCP server command is not configured.")
        return

    try:
        from contextlib import AsyncExitStack
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        mcp_exit_stack = AsyncExitStack()
        await mcp_exit_stack.__aenter__()

        server_params = StdioServerParameters(
            command=settings.mcp_server_command,
            args=settings.mcp_server_args,
        )

        read_stream, write_stream = await mcp_exit_stack.enter_async_context(
            stdio_client(server_params)
        )

        mcp_session = await mcp_exit_stack.enter_async_context(
            ClientSession(read_stream, write_stream)
        )

        await mcp_session.initialize()

        logger.info("MCP server connected successfully.")

    except Exception:
        logger.exception("MCP connection failed.")

        if mcp_exit_stack is not None:
            with suppress(Exception):
                await mcp_exit_stack.aclose()

        mcp_exit_stack = None
        mcp_session = None


# ============================================================
# INITIALIZE ALL INTEGRATIONS
# ============================================================

async def initialize_integrations() -> None:
    """
    Initialize optional integrations.

    Individual integration failures are logged and do not
    prevent the application from starting.
    """

    logger.info("Initializing integrations.")

    await connect_redis()
    await connect_mongodb()
    await connect_kafka()
    await connect_mcp()

    logger.info("Integration initialization finished.")


# ============================================================
# SHUTDOWN ALL INTEGRATIONS
# ============================================================

async def shutdown_integrations() -> None:
    """Close all initialized integration clients."""

    global redis_client
    global mongo_client
    global mongo_database
    global kafka_producer
    global mcp_session
    global mcp_exit_stack

    logger.info("Shutting down integrations.")

    if mcp_exit_stack is not None:
        with suppress(Exception):
            await mcp_exit_stack.aclose()

    mcp_exit_stack = None
    mcp_session = None

    if kafka_producer is not None:
        with suppress(Exception):
            await kafka_producer.stop()

    kafka_producer = None

    if redis_client is not None:
        with suppress(Exception):
            await redis_client.aclose()

    redis_client = None

    if mongo_client is not None:
        with suppress(Exception):
            mongo_client.close()

    mongo_client = None
    mongo_database = None

    logger.info("Integration shutdown completed.")
