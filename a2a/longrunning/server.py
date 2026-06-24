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

from executer import LongRunningExecutor


def build_a2a_server() -> FastAPI:
    app = FastAPI(title="Long Running A2A Sertver", version="1.0.0")
    
    agent_skill = AgentSkill(
        id="long_running_skill", 
        name="SES Skill", 
        description="Demonstrates SES lifecycle streaming events", 
        tags=["SES", "Task", "Async"]
    )
    
    agent_capabilities = AgentCapabilities(
        streaming=True
    )
    
    agent_card = AgentCard(
        name="Simple Event Schema (SES) Demo Server",
        description="A native FastAPI application running background workloads.",
        version="1.0",
        supported_interfaces=[
            AgentInterface(url="http://localhost:9999/", protocol_binding="JSONRPC")
        ],
        skills=[agent_skill],
        capabilities=agent_capabilities,
        default_input_modes=["text"],
        default_output_modes=["text"],
    )

    request_handler = DefaultRequestHandler(
        agent_executor=LongRunningExecutor(),
        task_store=InMemoryTaskStore(),
        agent_card=agent_card,
    )

    add_a2a_routes_to_fastapi(
        app,
        agent_card_routes=create_agent_card_routes(agent_card),
        jsonrpc_routes=create_jsonrpc_routes(request_handler, rpc_url="/"),
    )
    
    return app


if __name__ == "__main__":
    app_instance = build_a2a_server()
    # Run via local uvicorn process engine on port 9999
    uvicorn.run(app_instance, host="0.0.0.0", port=9999)





# def build_agent_card() -> AgentCard:
#     return AgentCard(
#         name="Long Running A2A Agent",
#         description="An A2A agent that simulates a long-running task with incremental updates.",
#         supported_interfaces=[
#             AgentInterface(url="http://localhost:8000/", protocol_binding="JSONRPC")
#         ],
#         version="1.0.0",
#         capabilities=AgentCapabilities(streaming=True),
#         skills=[
#             AgentSkill(
#                 id="long_task",
#                 name="Long Task",
#                 description="Runs a simulated 5-step long-running job with artifact updates.",
#                 tags=["long-running"],
#                 input_modes=["text"],
#                 output_modes=["text"],
#             )
#         ],
#         default_input_modes=["text"],
#         default_output_modes=["text"],
#     )


# def create_app() -> FastAPI:
#     agent_card = build_agent_card()
#     request_handler = DefaultRequestHandler(
#         agent_executor=LongRunningExecutor(),
#         task_store=InMemoryTaskStore(),
#         agent_card=agent_card,
#     )

#     app = FastAPI(title="Long Running A2A Agent")
#     add_a2a_routes_to_fastapi(
#         app,
#         agent_card_routes=create_agent_card_routes(agent_card),
#         jsonrpc_routes=create_jsonrpc_routes(request_handler, rpc_url="/"),
#     )
#     return app


# if __name__ == "__main__":
#     uvicorn.run(create_app(), host="0.0.0.0", port=8000)
