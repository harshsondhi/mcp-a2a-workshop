"""A2A Client — submits a task and registers a webhook for push updates.

Run (after server.py and webhook.py are both running):

    source /path/to/.venv/bin/activate
    python client.py

The client:
  1. Fetches the agent card (capabilities, skills, URL)
  2. Sends a message with a push-notification config (your webhook URL)
  3. Optionally reads streamed events on the same connection
"""

from __future__ import annotations

import asyncio

import httpx

from a2a.client import ClientConfig, ClientFactory
from a2a.client.card_resolver import A2ACardResolver
from a2a.helpers import get_stream_response_text, new_text_message
from a2a.types.a2a_pb2 import SendMessageRequest, TaskState

from models import AGENT_SERVER_URL, build_send_configuration


async def run_demo() -> None:
    async with httpx.AsyncClient(timeout=None) as http_client:
        # --- Discover the agent ------------------------------------------------
        resolver = A2ACardResolver(
            httpx_client=http_client,
            base_url=AGENT_SERVER_URL,
        )
        agent_card = await resolver.get_agent_card()
        print(f"Connected to agent: {agent_card.name}")
        print(f"  push_notifications={agent_card.capabilities.push_notifications}")
        print(f"  streaming={agent_card.capabilities.streaming}")

        # --- Build the A2A client ----------------------------------------------
        client = ClientFactory(
            config=ClientConfig(httpx_client=http_client, streaming=True)
        ).create(card=agent_card)

        # --- Prepare the request with webhook registration ---------------------
        request = SendMessageRequest(
            message=new_text_message("Execute long task with push notifications.")
        )
        request.configuration.CopyFrom(build_send_configuration())

        print("\nSending task (webhook registered in request configuration)…\n")

        # --- Stream events while the server also pushes to the webhook ---------
        async for event in client.send_message(request):
            kind = event.WhichOneof("payload")
            print(f"[CLIENT STREAM] event={kind}")

            if kind == "task":
                task = event.task
                state = TaskState.Name(task.status.state)
                print(f"  task_id={task.id} state={state}")

            elif kind == "status_update":
                update = event.status_update
                state = TaskState.Name(update.status.state)
                text = get_stream_response_text(event) or ""
                print(f"  state={state} text='{text}'")

            elif kind == "artifact_update":
                update = event.artifact_update
                text = ""
                for part in update.artifact.parts:
                    if part.HasField("text"):
                        text = part.text
                print(
                    f"  artifact={update.artifact.name!r} "
                    f"append={update.append} last_chunk={update.last_chunk} "
                    f"text='{text}'"
                )

        print("\nClient stream finished. Check the webhook terminal for pushed events.")


if __name__ == "__main__":
    asyncio.run(run_demo())
