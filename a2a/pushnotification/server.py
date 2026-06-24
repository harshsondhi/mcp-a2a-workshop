from __future__ import annotations

import httpx
import uvicorn
from fastapi import FastAPI
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import (
    add_a2a_routes_to_fastapi,
    create_agent_card_routes,
    create_jsonrpc_routes,
)
from a2a.server.tasks import (
    BasePushNotificationSender,
    InMemoryPushNotificationConfigStore,
    InMemoryTaskStore,
)
from a2a.types.a2a_pb2 import AgentCapabilities, AgentCard, AgentInterface, AgentSkill

from executor import PushTaskExecutor
from models import AGENT_SERVER_HOST, AGENT_SERVER_PORT, AGENT_SERVER_URL


def build_agent_card() -> AgentCard:
    """Describe what this agent can do (discovered by clients at startup)."""
    return AgentCard(
        name="Push Notification Demo Agent",
        description="Demonstrates A2A push notifications via an external webhook.",
        version="1.0.0",
        supported_interfaces=[
            AgentInterface(
                url=f"{AGENT_SERVER_URL}/",
                protocol_binding="JSONRPC"
            )
        ],
        skills=[
            AgentSkill(
                name="push_notification_demo",
                description="Demonstrates A2A push notifications via an external webhook.",
                id="push_notification_demo",
                tags=["push_notification", "demo"],
            )
            ],
        capabilities=AgentCapabilities(
             streaming=True,
             push_notifications=True,
            ),
        default_input_modes=["TEXT"],
        default_output_modes=["TEXT"],
    )
    
    
def build_server_app() -> FastAPI:
    """Create the FastAPI app with all A2A routes and handlers."""
    app = FastAPI(title="A2A Push Notification Demo Server")
    
    agent_card = build_agent_card()
    task_store = InMemoryTaskStore()
    push_config_store = InMemoryPushNotificationConfigStore()
    
    httpx_client = httpx.AsyncClient(timeout=10.0)
    
    push_sender = BasePushNotificationSender(
        httpx_client=httpx_client,
        config_store=push_config_store,
    )
    
    request_handler = DefaultRequestHandler(
        agent_executor=PushTaskExecutor(),
        task_store=task_store,
        agent_card=agent_card,
        push_config_store=push_config_store,
        push_sender=push_sender,
    )
    
    add_a2a_routes_to_fastapi(
        app=app,
        agent_card_routes=create_agent_card_routes(agent_card),
        jsonrpc_routes=create_jsonrpc_routes(request_handler, rpc_url="/"),
    )

    return app
    
    
    
if __name__ == "__main__":
    app = build_server_app()
    uvicorn.run(app, host=AGENT_SERVER_HOST, port=AGENT_SERVER_PORT)    
    