from __future__ import annotations

import asyncio
import os


import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

MCP_URL = os.environ.get("MCP_URL", "http://localhost:8300/mcp")
API_KEY = os.environ.get("mcp_api_key")

async def main() -> None:
    async with httpx.AsyncClient(headers={"x-api-key": API_KEY}) as http_client:
        async with streamable_http_client(url=MCP_URL, http_client=http_client) as (
            read_stream,
            write_stream,
            _,
        ):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                print("MCP Test: Session initialized successfully.")

                result = await session.list_tools()
                print(f"Available tools: {[tool.name for tool in result.tools]}")
                
                current = await session.call_tool(
                    name="get_current_weather",
                    arguments={"city": "Melbourne"},
                )
                print("Melbourne current:", current.structuredContent)

                forecast = await session.call_tool(
                    name="get_weather_forecast",
                    arguments={"city": "Brisbane", "days": 3},
                )
                print("Brisbane forecast:", forecast.structuredContent)
                
                
                
if __name__ == "__main__":
    asyncio.run(main())                