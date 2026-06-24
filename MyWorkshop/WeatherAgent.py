from __future__ import annotations

import os
from typing import List

import httpx



from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.helpers import new_text_message, new_text_status_update_event
from a2a.types.a2a_pb2 import TaskState
from beeai_framework.agents.react import ReActAgent
from beeai_framework.backend.chat import ChatModel
from beeai_framework.backend.message import SystemMessage
from beeai_framework.memory.token_memory import TokenMemory
from beeai_framework.tools import AnyTool
from beeai_framework.tools.mcp import MCPTool
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from dotenv import load_dotenv

load_dotenv()



MCP_URL = os.environ.get("MCP_URL", "http://localhost:8300/mcp")
MCP_API_KEY = os.environ.get("mcp_api_key")

WEATHER_TOOLS = {
    "lookup_city",
    "get_current_weather",
    "get_weather_forecast",
    "set_temperature_alert",
    "get_temperature_alert",
}


class WeatherAssistantAgent:
    def __init__(self) -> None:
        if not os.environ.get("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY environment value is not set.")
        
        self.llm = ChatModel.from_name("openai:gpt-4o-mini")
        self.memory = TokenMemory(self.llm, max_tokens=2000)
        self.tools: List[AnyTool] = []
        self.system_prompt = [
            "You are an Australian weather assistant.\n"
            "Help users with weather for Australian cities stored in the database.\n"
            "Rules:\n"
            "1) If no city is mentioned, ask: 'Which Australian city would you like weather for?'\n"
            "2) Use lookup_city first if the city name is unclear or misspelled.\n"
            "3) For current conditions, call get_current_weather.\n"
            "4) For multi-day outlook, call get_weather_forecast.\n"
            "5) For heat alerts, use set_temperature_alert or get_temperature_alert.\n"
            "6) If a tool returns error or city not found, say exactly: 'City not found'.\n"
            "7) Summarize weather clearly in plain English with °C temperatures.\n"
            "8) Only discuss weather. Do not output MCP or tool instructions.\n"
        ]
        
        
    async def invoke(self,user_text: str) -> str:
        async with httpx.AsyncClient(headers={"x-api-key": MCP_API_KEY}) as http_client:
            async with streamable_http_client(url=MCP_URL, http_client=http_client) as (
                read_stream,
                write_stream,
                _,
            ):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    if not self.tools:
                        mcp_tools = await MCPTool.from_client(client=session)
                        self.tools = [t for t in mcp_tools if t.name in WEATHER_TOOLS]

                    if not any(isinstance(msg, SystemMessage) for msg in self.memory.messages):
                        await self.memory.add(SystemMessage(self.system_prompt), 0)
                        
                    agent = ReActAgent(
                        llm=self.llm,
                        tools=self.tools,
                        memory=self.memory)    
                    
                    result = await agent.run(user_text)
                    return result.output[-1].text
                
                
                
                
                
class WeatherAgentExecutor(AgentExecutor):
    """An AgentExecutor that uses the WeatherAssistantAgent to handle requests."""

    def __init__(self) -> None:
        self.weather_agent = WeatherAssistantAgent()

    async def execute(self, request_context: RequestContext, event_queue: EventQueue) -> None:
        user_text = "Hello"
        if request_context.message and request_context.message.parts:
            for part in request_context.message.parts:
                if part.HasField("text") and part.text:
                    user_text = part.text
                    break

        response = await self.weather_agent.invoke(user_text)
        await event_queue.enqueue_event(new_text_message(response))

    async def cancel(self, request_context: RequestContext, event_queue: EventQueue) -> None:
        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=request_context.task_id,
                context_id=request_context.context_id,
                state=TaskState.TASK_STATE_CANCELED,
                text="Task cancelled.",
            )
        )
