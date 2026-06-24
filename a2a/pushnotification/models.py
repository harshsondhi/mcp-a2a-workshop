from __future__ import annotations
import os
from dataclasses import dataclass
from a2a.types.a2a_pb2 import SendMessageConfiguration, TaskPushNotificationConfig

AGENT_SERVER_HOST = "0.0.0.0"
AGENT_SERVER_PORT = 9998
AGENT_SERVER_URL = f"http://localhost:{AGENT_SERVER_PORT}"

WEBHOOK_HOST = "0.0.0.0"
WEBHOOK_PORT = 8000
WEBHOOK_URL = f"http://localhost:{WEBHOOK_PORT}/notifications"

NOTIFICATION_TOKEN = os.environ.get("NOTIFICATION_TOKEN", "")

@dataclass(frozen=True)
class WebhookNotification:
    kind: str
    task_id: str
    summary: str
    
    
def build_push_notification_config() -> TaskPushNotificationConfig:
    """Build the webhook registration the client attaches to a task request.

    In A2A, a *push notification config* tells the server:
      - *where* to POST updates (``url``)
      - *how* to authenticate (``token`` sent as ``X-A2A-Notification-Token``)

    The server stores this config keyed by ``task_id`` and looks it up whenever
    the executor emits a new event.
    """
    config = TaskPushNotificationConfig()
    config.url = WEBHOOK_URL
    config.token = NOTIFICATION_TOKEN
    return config


def build_send_configuration() -> SendMessageConfiguration:
    """Wrap the push config inside ``SendMessageConfiguration``.

    When the client sends a message, it can attach configuration that applies
    only to that request. ``task_push_notification_config`` is the field that
    registers the webhook for the task created by this message.
    """
    configuration = SendMessageConfiguration()
    configuration.task_push_notification_config.CopyFrom(
        build_push_notification_config()
    )
    return configuration
    
    
    
    