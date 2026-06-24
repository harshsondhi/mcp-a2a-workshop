from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.prompts.base import AssistantMessage, UserMessage

mcp = FastMCP("Debugger Server")


@mcp.prompt(
    name="debug_code",
    title="Debug Code",
    description="A prompt for debugging code.",
)
def debug_code(code: str) -> list[UserMessage | AssistantMessage]:
    """Sets up a conversational context to debug user source code."""
    return [
        UserMessage(content=f"I need help debugging this code:\n\n{code}"),
        AssistantMessage(content="I see you have some code. What specific errors are you running into, and what fixes have you tried so far?"),
    ]





I see you have some code. What specific errors are you running into, and what fixes have you tried so far?
I need help debugging this code:

def calculate_average(numbers)       total = 0       for num in numbers:           total =+ num       return total / len(numbers) 



vresult = calculate_average([10, 20, 30])   print("Average is: " + result)

/Library/Frameworks/Python.framework/Versions/3.12/bin/mcp


/Users/harshbsondhi/GenAICourses/udamy/MCPA2Aaussiearef/harshWS/.venv/bin/mcp

