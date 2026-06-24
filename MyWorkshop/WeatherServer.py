from __future__ import annotations

import os

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import (
    add_a2a_routes_to_fastapi,
    create_agent_card_routes,
    create_jsonrpc_routes,
)
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill

from WeatherAgent import WeatherAgentExecutor


def build_agent_card() -> AgentCard:
    return AgentCard(
        name="Weather Agent",
        description="A simple weather agent that provides weather information for Australian cities.",
        version="1.0.0",
        supported_interfaces=[
            AgentInterface(url="http://localhost:9300/", protocol_binding="JSONRPC")
        ],
        default_input_modes=["text"],
        default_output_modes=["text"],
        skills=[
            AgentSkill(
                id="weather_assistant",
                name="Weather Assistant",
                description="Provides weather information for Australian cities.",
                tags=["weather", "assistant"],
                input_modes=["text"],
                output_modes=["text"],
            )
        ],
        capabilities=AgentCapabilities(streaming=False),
    )


def create_app() -> FastAPI:
    agent_card = build_agent_card()
    request_handler = DefaultRequestHandler(
        agent_executor=WeatherAgentExecutor(),
        task_store=InMemoryTaskStore(),
        agent_card=agent_card,
    )

    app = FastAPI(title="Weather Agent")
    add_a2a_routes_to_fastapi(
        app,
        agent_card_routes=create_agent_card_routes(agent_card),
        jsonrpc_routes=create_jsonrpc_routes(request_handler, rpc_url="/"),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:8380", "http://127.0.0.1:8380"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    if os.environ.get("GOOGLE_AUTH_DISABLED") != "1":
        from shared.google_auth import GoogleAuthMiddleware
        app.add_middleware(GoogleAuthMiddleware)

    return app


if __name__ == "__main__":
    uvicorn.run(create_app(), host="0.0.0.0", port=9300)
