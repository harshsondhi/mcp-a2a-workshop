import asyncio
import os
from dotenv import load_dotenv
from openai import AsyncOpenAI
from mcp.types import TextContent
from mcp.client.streamable_http import streamable_http_client
from mcp import ClientSession, types



load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

llm_client = AsyncOpenAI(api_key=OPENAI_API_KEY)

async def production_sampling_handler(context: any, params: types.CreateMessageRequest) -> types.CreateMessageResult:
    """
    Handles downstream sampling requests from the MCP server.
    Converts MCP message formatting safely into OpenAI format.
    """
    try:
        
        openai_messages=[]
        
        if params.systemPrompt:
            openai_messages.append({"role": "system", "content": params.systemPrompt})
            
        for msg in params.messages:
            if isinstance(msg.content, TextContent):
                openai_messages.append({"role": msg.role, "content": msg.content.text})
            elif hasattr(msg.content, 'type') and msg.content.type == "text":
                openai_messages.append({"role": msg.role, "content": msg.content.text})
            else:
                openai_messages.append({"role": msg.role, "content": str(msg.content)  })    
                    
        response = await llm_client.chat.completions.create(
            model="gpt-4o",
            messages=openai_messages,
            max_tokens=params.maxTokens or 1024
        )

        lm_output = response.choices[0].message.content

        return types.CreateMessageResult(
            role="assistant",
            content= TextContent(type="text", text=lm_output),
            model="gpt-4o"
        )
        
    except Exception as e:
        return types.CreateMessageResult(
            role="assistant",
            content= TextContent(type="text", text=f"An error occurred: {str(e)}"),
            model = "error-fallback"
        )
        
        
        
async def main():
    server_url = "http://localhost:8000/mcp"  # Update with your MCP server URL        
    topic = input("Enter the topic to subscribe to (e.g., 'sampling_requests'): ")
    async with streamable_http_client(server_url) as (read_stream, write_stream,_):
        async with ClientSession(read_stream, write_stream, sampling_callback=production_sampling_handler) as session:
            await session.initialize()
            
            tool_result = await session.call_tool(
                name="analyze_feedback", 
                arguments={"topic": topic}
            )
            print("\n--- Final Analysis Result ---")
            print(tool_result.content[0].text)
            
if __name__ == "__main__":    
    asyncio.run(main())