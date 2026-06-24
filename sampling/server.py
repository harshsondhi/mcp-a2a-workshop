from mcp.server.fastmcp import FastMCP, Context
from mcp.types import SamplingMessage, TextContent


mcp = FastMCP("Advance Analysis engine for feedback sampling")


@mcp.tool("analyze_feedback", "Analyze feedback messages and provide insights.")
async def analyze_feedback(topic: str, ctx: Context) -> str:
    """
    Leverages client sampling to perform automated sentiment and summary evaluations.
    """
    # Build structured execution requirements for the client LLM
    system_instruction = "You are a data evaluation specialist. Provide brief, high-density bulleted targets."
    user_prompt = f"Analyze market sentiments, risks, and benefits regarding: {topic}"
    
    try:
        # Call back up to client host infrastructure
        result = await ctx.session.create_message(
            messages=[
                SamplingMessage(
                    role="user",
                    content=TextContent(type="text", text=user_prompt),
                )
            ],
            system_prompt=system_instruction,
            max_tokens=250,
        )
        
        # Safe structural parsing of text variants
        if hasattr(result.content, 'text'):
            raw_text = result.content.text
        elif isinstance(result.content, dict) and 'text' in result.content:
            raw_text = result.content['text']
        else:
            raw_text = str(result.content)
            
        return f"PROCESSED INSIGHTS:\n{raw_text}"
        
    except Exception as network_or_protocol_error:
        return f"Server failed to sample host: {str(network_or_protocol_error)}"
    
if __name__ == "__main__":
    mcp.run(transport='streamable-http')