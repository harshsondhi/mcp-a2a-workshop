from __future__ import annotations

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel

mcp = FastMCP(
    "greetings-server",
    host="127.0.0.1",
    port=8000,
    stateless_http=True,
)


class Greeting(BaseModel):
    message: str


@mcp.tool(name="greetings")
def greetings(name: str) -> Greeting:
    """Return a personalised greeting for the given name."""
    return Greeting(message=f"Special greetings to, {name}")


if __name__ == "__main__":
    mcp.run(transport="streamable-http")