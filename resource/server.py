from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

mcp = FastMCP("MCP Server")

class ApplicationConfig(BaseModel):
    server_name: str = Field(
        description="Name of the MCP server."
    )
    version: str = Field(
        description="Current server version."
    )
    environment: str = Field(
        description="Deployment environment."
    )
    help_message: str = Field(
        description="Instructions for getting started."
    )

@mcp.resource(
    "config://app",
    name="config",
    title="Application Configuration",
    description="Provides application metadata and configuration information."
)
def get_configuration() -> ApplicationConfig:
    """
    Retrieve application configuration and metadata.

    Returns:
        ApplicationConfig: Configuration details and user guidance
        for interacting with the MCP server.
    """
    return ApplicationConfig(
        server_name="My MCP Server",
        version="1.0.0",
        environment="development",
        help_message="Type 'help' to view available commands."
    )



class UserProfile(BaseModel):
    user_id: str


@mcp.resource(
    "users://{user_id}/profile",
    name="User Profile",
    title="User profile",
    description="Displays a welcome message to users connecting to the MCP server."
)
def welcome(user_id: str) -> str:
    profile = UserProfile(user_id=user_id)

    return (
        f"Welcome to the MCP server, user {profile.user_id}! "
        "Type 'help' for a list of commands."
    )