"""Webhook Receiver — the client's HTTP endpoint for push notifications.

Run (in a separate terminal):

    source /path/to/.venv/bin/activate
    python webhook.py

When the A2A server has an update for your task, it POSTs JSON to:
    http://localhost:8000/notifications

This is the *push* half of push notifications: the server calls *you*,
instead of you repeatedly asking the server for status (polling).
"""

from __future__ import annotations

import uvicorn
from fastapi import FastAPI, Header, HTTPException, Request

from a2a.types.a2a_pb2 import TaskState
from models import NOTIFICATION_TOKEN, WEBHOOK_HOST, WEBHOOK_PORT, WebhookNotification


app = FastAPI(title="A2A Webhook Receiver")


def _task_state_name(raw_state: str | int) -> str:
    """Convert protobuf enum names like TASK_STATE_WORKING → working."""
    if isinstance(raw_state, int):
        return TaskState.Name(raw_state).removeprefix("TASK_STATE_").lower()
    name = str(raw_state)
    return name.removeprefix("TASK_STATE_").lower()


def parse_notification(payload: dict) -> WebhookNotification:
    """Turn the raw JSON body from the A2A server into a friendly summary."""
    if "statusUpdate" in payload:
        update = payload["statusUpdate"]
        state = _task_state_name(update["status"]["state"])
        text = ""
        message = update["status"].get("message")
        if message:
            for part in message.get("parts", []):
                if "text" in part:
                    text = part["text"]
                    break
        return WebhookNotification(
            kind="status_update",
            task_id=update.get("taskId", update.get("task_id", "unknown")),
            summary=f"status={state} message='{text}'",
        )

    if "artifactUpdate" in payload:
        update = payload["artifactUpdate"]
        artifact = update.get("artifact", {})
        text = ""
        for part in artifact.get("parts", []):
            if "text" in part:
                text = part["text"]
                break
        return WebhookNotification(
            kind="artifact_update",
            task_id=update.get("taskId", update.get("task_id", "unknown")),
            summary=f"artifact={artifact.get('name', '?')} text='{text}'",
        )

    if "task" in payload:
        task = payload["task"]
        state = _task_state_name(task["status"]["state"])
        return WebhookNotification(
            kind="task",
            task_id=task.get("id", "unknown"),
            summary=f"full task snapshot state={state}",
        )

    return WebhookNotification(
        kind="message",
        task_id="n/a",
        summary=str(payload),
    )


@app.post("/notifications")
async def handle_push_notification(
    request: Request,
    x_a2a_notification_token: str | None = Header(None),
) -> dict[str, str]:
    """Receive one push notification from the A2A server."""
    if x_a2a_notification_token != NOTIFICATION_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid notification token")

    payload = await request.json()
    notification = parse_notification(payload)

    print(
        f"[WEBHOOK] kind={notification.kind} "
        f"task_id={notification.task_id} {notification.summary}"
    )

    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run(app, host=WEBHOOK_HOST, port=WEBHOOK_PORT)
