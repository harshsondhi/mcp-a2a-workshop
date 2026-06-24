from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel
import asyncio

class GreetResponse(BaseModel):
    message: str

# Initialize FastMCP 
mcp = FastMCP(name="GreetServer", debug=True)

# Register the tool
@mcp.tool(description="Greet a user with a personalized message.")
def greetings(name: str) -> GreetResponse:
    """
    Display a welcome message for a user connecting to the MCP server.
    Args:
        name (str): The user's name to include in the personalized greeting.
    """
    print("Welcome to the MCP server!")
    print(f"Type 'help' for a list of commands, {name}.")
    return GreetResponse(message=f"Hello, {name}! Welcome to the MCP server!")

# The magic happens here - HTTP streamable transport!
if __name__ == "__main__":
    mcp.run(transport="streamable-http")
