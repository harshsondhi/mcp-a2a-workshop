"""A2A client for the Weather Agent server (no Google auth)."""
from __future__ import annotations

import asyncio

import httpx
from a2a.client import ClientFactory, ClientConfig
from a2a.client.card_resolver import A2ACardResolver
from a2a.helpers import new_text_message
from a2a.types import Role, SendMessageRequest

SERVER_URL = "http://localhost:9300"


async def send(text: str) -> None:
    async with httpx.AsyncClient(timeout=60.0) as http_client:
        resolver = A2ACardResolver(
            httpx_client=http_client,
            base_url=SERVER_URL,
            agent_card_path="/.well-known/agent-card.json",
        )
        agent_card = await resolver.get_agent_card()
        print(f"Connected to: {agent_card.name} (v{agent_card.version})")

        client = ClientFactory(config=ClientConfig(httpx_client=http_client)).create(
            card=agent_card
        )

        request = SendMessageRequest(
            message=new_text_message(text=text, role=Role.ROLE_USER)
        )

        print(f"You: {text}")
        print("Agent: ", end="", flush=True)
        async for event in client.send_message(request):
            if event.HasField("message"):
                for part in event.message.parts:
                    if part.HasField("text"):
                        print(part.text, end="", flush=True)
            elif event.HasField("status_update"):
                status = event.status_update.status
                if status.HasField("message"):
                    for part in status.message.parts:
                        if part.HasField("text"):
                            print(part.text, end="", flush=True)
        print()


async def main() -> None:
    await send("What's the weather like in Sydney right now?")


if __name__ == "__main__":
    asyncio.run(main())
