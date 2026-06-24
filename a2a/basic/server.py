import uvicorn
from fastapi import FastAPI

from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import (
    add_a2a_routes_to_fastapi,
    create_agent_card_routes,
    create_jsonrpc_routes,
)
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill

from executor import OpenAIAgentExecutor


def build_agent_card() -> AgentCard:
    return AgentCard(
        name="OpenAI A2A Agent",
        description="A simple A2A agent powered by OpenAI GPT-4o.",
        supported_interfaces=[
            AgentInterface(url="http://localhost:9999/", protocol_binding="JSONRPC")
        ],
        version="1.0.0",
        capabilities=AgentCapabilities(streaming=False),
        skills=[
            AgentSkill(
                id="chat",
                name="Chat",
                description="Responds to user messages using GPT-4o.",
                tags=["chat"],
                input_modes=["text"],
                output_modes=["text"],
            )
        ],
        default_input_modes=["text"],
        default_output_modes=["text"],
    )


def create_app() -> FastAPI:
    agent_card = build_agent_card()
    request_handler = DefaultRequestHandler(
        agent_executor=OpenAIAgentExecutor(),
        task_store=InMemoryTaskStore(),
        agent_card=agent_card,
    )

    app = FastAPI(title="OpenAI A2A Agent")
    add_a2a_routes_to_fastapi(
        app,
        agent_card_routes=create_agent_card_routes(agent_card),
        jsonrpc_routes=create_jsonrpc_routes(request_handler, rpc_url="/"),
    )
    return app


if __name__ == "__main__":
    uvicorn.run(create_app(), host="0.0.0.0", port=9999)
