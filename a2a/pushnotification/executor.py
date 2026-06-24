import os
import uuid
from pathlib import Path

from dotenv import load_dotenv
from openai import AsyncOpenAI

from a2a.helpers import (
    new_task,
    new_text_artifact_update_event,
    new_text_status_update_event,
)
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types.a2a_pb2 import TaskState

# Always load secrets from .env next to this file, regardless of cwd.
ENV_FILE = Path(__file__).with_name(".env")
load_dotenv(ENV_FILE)

# Short question templates — {task} is replaced with the user's message text.
LLM_QUESTIONS = [
    "In one short sentence, what is the main goal of this task: {task}",
    "Name one first step to start this task: {task}",
    "Name one thing that could go wrong with: {task}",
    "In one short sentence, what does success look like for: {task}",
]


class PushTaskExecutor(AgentExecutor):
    def __init__(self) -> None:
        load_dotenv(ENV_FILE)
        
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables.")
        self._model = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
        self.llm = AsyncOpenAI(api_key=api_key)
        
        
        
    async def _ask_openai(self, question:str)  -> str:
        """Send one small question to OpenAI and return a short text answer.""" 
        response = await self.llm.chat.completions.create(
            model=self._model,
            messages=[
                {
                    "role": "system", 
                    "content": (
                        "You are a helpful assistant. Answer in one or two short "
                        "sentences only. Be concise."
                    )
                },
                {"role": "user", "content": question}
                ],
            max_tokens=120,
        )
        return response.choices[0].message.content.strip()
    
    
    
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        user_text=""
        if context.message and context.message.parts:
            for part in context.message.parts:
                if part.HasField("text") and part.text:
                    user_text = part.text
                    break

        if not user_text:
            user_text = "Execute long task with push notifications."
            
            
        await event_queue.enqueue_event(
            new_task(
                task_id=context.task_id,
                context_id=context.context_id,
                state=TaskState.TASK_STATE_SUBMITTED,
            )
        )    
        
        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=context.task_id,
                context_id=context.context_id,
                state=TaskState.TASK_STATE_SUBMITTED,
                text=f"Task accepted: '{user_text!r}'",
            )
        )
        
        
        artifact_id =str(uuid.uuid4())
        total_steps = len(LLM_QUESTIONS)
        for i, q_template in enumerate(LLM_QUESTIONS):
            question = q_template.format(task=user_text)
            try:
                answer = await self._ask_openai(question)
            except Exception as e:
                answer = f"OpenAI Error: {e}"
                
            chunk_text = f"Q{i+1}: {question}\nA{i+1}: {answer}"
    
            await event_queue.enqueue_event(
                new_text_status_update_event(
                    task_id=context.task_id,
                    context_id=context.context_id,
                    state=TaskState.TASK_STATE_WORKING,
                    text=f"Step {i+1}/{total_steps}: {question} -> {chunk_text}",
                )
            ) 
            
            await event_queue.enqueue_event(
                new_text_artifact_update_event(
                    task_id=context.task_id,
                    context_id=context.context_id,
                    artifact_id=artifact_id,
                    name="llm_answers",
                    text=f"{question}\n{chunk_text}",
                    append=(i > 0),
                    last_chunk=(i == total_steps - 1),
                )
            )
            
            await event_queue.enqueue_event(
                new_text_status_update_event(
                    task_id=context.task_id,
                    context_id=context.context_id,
                    state=TaskState.TASK_STATE_WORKING,
                    text=f"Received answer {i+1}/{total_steps}, moving on…",
                )
            )
            
            
        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=context.task_id,
                context_id=context.context_id,
                state=TaskState.TASK_STATE_COMPLETED,
                text=f"Finished all {total_steps} OpenAI questions.",
            )
        )    
        
        
    async def cancel(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=context.task_id,
                context_id=context.context_id,
                state=TaskState.TASK_STATE_CANCELED,
                text="Task was cancelled by the client.",
            )
        )    