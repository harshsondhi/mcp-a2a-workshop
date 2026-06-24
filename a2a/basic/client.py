import asyncio
import httpx
from a2a.client import ClientFactory, ClientConfig
from a2a.client.card_resolver import A2ACardResolver
from a2a.helpers import new_text_message
from a2a.types import Role, SendMessageRequest

async def main():

    SERVER_URL = "http://localhost:9999"

    async with httpx.AsyncClient(timeout=60.0) as http_client:

        resolver = A2ACardResolver(
            httpx_client=http_client,
            base_url=SERVER_URL,
            agent_card_path="/.well-known/agent-card.json"
        )

        agent_card = await resolver.get_agent_card()
        print(f"Fetched Agent Card: {agent_card.name} - {agent_card.description}")

        config = ClientConfig(httpx_client=http_client)
        factory = ClientFactory(config=config)
        client = factory.create(card=agent_card)

        user_message = new_text_message(
            text="Explain the concept of decorators in Python.",
            role=Role.ROLE_USER,
        )

        request = SendMessageRequest(message=user_message)

        print(f"Connecting to: {agent_card.name} (v{agent_card.version})...\n")

        print("Response: ", end="", flush=True)
        async for response_event in client.send_message(request):
            if response_event.HasField("message"):
                for part in response_event.message.parts:
                    if part.HasField("text"):
                        print(part.text, end="", flush=True)
            elif response_event.HasField("status_update"):
                status = response_event.status_update.status
                if status.HasField("message"):
                    for part in status.message.parts:
                        if part.HasField("text"):
                            print(part.text, end="", flush=True)
        print("\n\nStream session terminated.")


if __name__ == "__main__":
    asyncio.run(main())
