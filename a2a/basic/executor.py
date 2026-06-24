import os
from dotenv import load_dotenv
from openai import AsyncOpenAI

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.helpers import new_text_message, new_text_status_update_event
from a2a.types.a2a_pb2 import TaskState

load_dotenv()


class OpenAiagent:
    def __init__(self):
        self.client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    async def invoke_stream(self, prompt: str):
        """Streams response tokens from OpenAI API using proper delta tracking."""
        try:
            stream = await self.client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1024,
                stream=True
            )
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            yield f"\n[Executor Error]: {str(e)}"
            
            
class OpenAIAgentExecutor(AgentExecutor):
    """Executes agent tasks using OpenAIAgent compliant with v1.1.0 structural layouts."""
    def __init__(self):
        super().__init__()
        self.agent = OpenAiagent()  
    

    async def execute(self, request_context: RequestContext, event_queue: EventQueue):

        user_prompt = "Hello"
        if request_context.message and request_context.message.parts:
            for part in request_context.message.parts:
                if part.HasField("text") and part.text:
                    user_prompt = part.text
                    break

        full_response = ""
        async for token in self.agent.invoke_stream(user_prompt):
            full_response += token

        await event_queue.enqueue_event(new_text_message(full_response))
            
            
    async def cancel(self, request_context: RequestContext, event_queue: EventQueue):
        cancel_event = new_text_status_update_event(
            task_id=request_context.task_id,
            context_id=request_context.context_id,
            state=TaskState.TASK_STATE_CANCELED,
            text="Task cancelled.",
        )
        await event_queue.enqueue_event(cancel_event)

