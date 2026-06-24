import asyncio
import uuid
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.helpers import new_task, new_text_status_update_event, new_text_artifact_update_event
from a2a.types.a2a_pb2 import TaskState


class LongRunningExecutor(AgentExecutor):

    def __init__(self):
        self._active_tasks = {}

    async def _run_job(self, context: RequestContext, event_queue: EventQueue):
        try:
            artifact_id = str(uuid.uuid4())
            for i in range(5):
                await asyncio.sleep(2)
                await event_queue.enqueue_event(new_text_status_update_event(
                    task_id=context.task_id,
                    context_id=context.context_id,
                    state=TaskState.TASK_STATE_WORKING,
                    text=f"Processing step {i + 1}/5",
                ))
                await event_queue.enqueue_event(new_text_artifact_update_event(
                    task_id=context.task_id,
                    context_id=context.context_id,
                    artifact_id=artifact_id,
                    name="output",
                    text=f"Output from segment {i}",
                    append=(i > 0),
                    last_chunk=(i == 4),
                ))

            await event_queue.enqueue_event(new_text_status_update_event(
                task_id=context.task_id,
                context_id=context.context_id,
                state=TaskState.TASK_STATE_COMPLETED,
                text="All processing stages completed successfully.",
            ))
        except Exception:
            await event_queue.enqueue_event(new_text_status_update_event(
                task_id=context.task_id,
                context_id=context.context_id,
                state=TaskState.TASK_STATE_CANCELED,
                text="Execution forcefully aborted.",
            ))
            raise

    async def execute(self, context: RequestContext, event_queue: EventQueue):
        user_text = ""
        if context.message and context.message.parts:
            for part in context.message.parts:
                if part.HasField("text") and part.text:
                    user_text = part.text
                    break

        await event_queue.enqueue_event(new_task(
            task_id=context.task_id,
            context_id=context.context_id,
            state=TaskState.TASK_STATE_SUBMITTED,
        ))

        await event_queue.enqueue_event(new_text_status_update_event(
            task_id=context.task_id,
            context_id=context.context_id,
            state=TaskState.TASK_STATE_SUBMITTED,
            text=f"Request received: '{user_text[:20]}...'",
        ))

        run_task = asyncio.get_running_loop().create_task(
            self._run_job(context, event_queue)
        )
        self._active_tasks[context.task_id] = run_task

        try:
            await run_task
        except asyncio.CancelledError:
            pass
        finally:
            self._active_tasks.pop(context.task_id, None)

    async def cancel(self, context: RequestContext, event_queue: EventQueue):
        task = self._active_tasks.get(context.task_id)
        if task:
            task.cancel()
        await event_queue.enqueue_event(new_text_status_update_event(
            task_id=context.task_id,
            context_id=context.context_id,
            state=TaskState.TASK_STATE_CANCELED,
            text="Execution forcefully aborted by client or runtime.",
        ))
