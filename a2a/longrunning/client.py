import asyncio
import httpx

from a2a.client import ClientFactory, ClientConfig
from a2a.client.card_resolver import A2ACardResolver

from a2a.helpers import new_text_message
from a2a.types import SendMessageResponse
from a2a.types.a2a_pb2 import SendMessageRequest, TaskState


AGENT_URL = "http://localhost:9999"


async def main():
    async with httpx.AsyncClient(timeout=None) as http_client:
        resolver = A2ACardResolver(
            httpx_client=http_client,
            base_url=AGENT_URL,
            )

        agent_card = await resolver.get_agent_card()

        client = ClientFactory(
            config=ClientConfig(httpx_client=http_client)
        ).create(
            card=agent_card,
        )
        
        request = SendMessageRequest(
            message=new_text_message(
                text="Execute the task"
            )
        )

        async for event in client.send_message(request):
            kind = event.WhichOneof("payload")
            print(f"\nEVENT: {kind}")

            if kind == "task":
                t = event.task
                print(f"  Task id={t.id}  state={TaskState.Name(t.status.state)}")
            elif kind == "status_update":
                su = event.status_update
                state_name = TaskState.Name(su.status.state)
                text = ""
                for part in su.status.message.parts:
                    if part.HasField("text"):
                        text = part.text
                        break
                print(f"  State={state_name}  message='{text}'")
            elif kind == "artifact_update":
                au = event.artifact_update
                text = ""
                for part in au.artifact.parts:
                    if part.HasField("text"):
                        text = part.text
                        break
                print(f"  Artifact name={au.artifact.name!r}  append={au.append}  last_chunk={au.last_chunk}  text='{text}'")
                
                
                
if __name__ == "__main__":
    asyncio.run(main())                