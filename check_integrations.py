
import asyncio

from backend import integrations


async def main():

    print("Starting integration tests...")

    await integrations.initialize_integrations()

    print("\nConnection results:")

    if integrations.redis_client is not None:
        print("Redis: CONNECTED")
    else:
        print("Redis: NOT CONNECTED")

    if integrations.mongo_database is not None:
        print("MongoDB: CONNECTED")
    else:
        print("MongoDB: NOT CONNECTED")

    if integrations.kafka_producer is not None:
        print("Kafka: CONNECTED")
    else:
        print("Kafka: DISABLED OR NOT CONNECTED")

    if integrations.mcp_session is not None:
        print("MCP: CONNECTED")
    else:
        print("MCP: NOT CONFIGURED")

    await integrations.shutdown_integrations()

    print("\nIntegration test completed.")


if __name__ == "__main__":
    asyncio.run(main())
