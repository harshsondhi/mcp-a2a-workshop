import os
from dotenv import load_dotenv
import asyncio
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client   
from fastmcp.client.auth import BearerAuth

load_dotenv()

print(os.getenv("CLIENT_ID"))
print(os.getenv("CLIENT_SECRET"))

async def get_bearer_token(client_id:str,client_secret:str, token_endpoint:str, scopes: list[str] = None) -> str:
    async with httpx.AsyncClient() as client:
        response = await client.post(
            token_endpoint,
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
                "audience": os.getenv("AUDIENCE"),
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        response.raise_for_status()
        return response.json()["access_token"]
    




async def main():
    client_id = os.getenv("CLIENT_ID")
    client_secret = os.getenv("CLIENT_SECRET")
    token_endpoint = os.getenv("TOKEN_URL")
    scopes=None
    access_token = await get_bearer_token(client_id, client_secret, token_endpoint, scopes)
    print("Access Token:", access_token)
    
    async with httpx.AsyncClient(auth=BearerAuth(access_token)) as http_client:
        async with streamable_http_client(
            url="http://localhost:8000/mcp",
            http_client=http_client 
            ) as (read_stream, write_stream, _):
              async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tools = await session.list_tools()
                print(f"Available tools: {[tool.name for tool in tools.tools]}")
                
                greeting_tool = next((tool for tool in tools.tools if tool.name == "Greetings"), None)
                if greeting_tool:
                    tool_result = await session.call_tool(name="Greetings", arguments={"name": "Aref"})
                    if tool_result.structuredContent:
                        print("Greeting:", tool_result.structuredContent.get("message"))
                    elif tool_result.content:
                        print("Greeting:", tool_result.content[0].text)
                


if __name__ == "__main__":
    asyncio.run(main())