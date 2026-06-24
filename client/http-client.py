import asyncio
import logging
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

logging.basicConfig(level=logging.INFO)

async def main():
    print("--- STEP 1: Connecting to the MCP Server ---")
    server_url = "http://localhost:8000/mcp"
    
    async with streamable_http_client(url=server_url) as(read_stream, write_stream, _):
        print("Connected! Network streams created.")
        print(f"Read Stream: {type(read_stream)}")
        print(f"Write Stream: {type(write_stream)}")
        
        async with ClientSession(read_stream, write_stream) as session:
            print("Client session established with the MCP server.")
            print(f"Session Object: {session}")
            
            print("Sending initialization handshake to server...")
            await session.initialize()
            print("Handshake complete! Client and Server understand each other.")
            
            print("\n--- STEP 3: Requesting Available Tools ---")
            tools_res = await session.list_tools()
            all_tools_list = tools_res.tools
            print(f"Tools available on the server: {all_tools_list}")
            
            greetings_tool = None
            
            for tool in all_tools_list:
                if tool.name == "Greetings":
                    print("  -> Success! Found the 'Greetings' tool matches.")
                    greetings_tool = tool
                    break
            
            if greetings_tool is None:
                print("Error: The server does not have a tool named 'Greetings'.")
                return # Stop the program early
            
            print("\n--- STEP 5: Inspecting Tool Requirements ---")
            # Every tool tells the client what arguments it expects (like a schema)
            print(f"Tool Description: {greetings_tool.description}")
            print(f"Expected Input Arguments: {greetings_tool.inputSchema}")
            print(f"Tool Annotations: {greetings_tool.annotations}")

            print("\n--- STEP 6: Calling the Tool (The Execution Phase) ---")
            # Under the hood, this packs your arguments into JSON and waits for a response
            payload_arguments = {"name": "harshsondhi"}
            print(f"Sending request to execute 'Greetings' with arguments: {payload_arguments}")
            tool_response = await session.call_tool(greetings_tool.name, payload_arguments)
            print(f"Tool Response: {tool_response}")
            
            print("\n--- STEP 7: Parsing the Result Structure ---")
            # The server response can contain text, structured JSON, images, or files.
            # Your server returns 'structuredContent' (usually a Python dictionary).
            content_dict = tool_response.structuredContent
            print(f"Raw structured data returned: {content_dict}")
            
            # Safely extract the final message string using standard dictionary access
            final_message = content_dict.get("message")
            print(f"\nFinal Printed Output: {final_message}")
    

if __name__ == "__main__":
    asyncio.run(main())