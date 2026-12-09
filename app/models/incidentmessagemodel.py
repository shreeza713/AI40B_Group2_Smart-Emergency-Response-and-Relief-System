"""Persistent message storage for incident responder conversations."""

import json
import os
from datetime import datetime

from flask import current_app


class IncidentMessageModel:
    """Store incident chat messages in the Flask instance directory."""

    MAX_MESSAGE_LENGTH = 1000

    @classmethod
    def file_path(cls):
        configured_path = current_app.config.get("INCIDENT_MESSAGES_FILE")
        if configured_path:
            return configured_path
        return os.path.join(current_app.instance_path, "incident_messages.json")

    @classmethod
    def _load(cls):
        try:
            with open(cls.file_path(), "r", encoding="utf-8") as file:
                messages = json.load(file)
        except FileNotFoundError:
            return []
        except OSError:
            current_app.logger.exception("Could not read incident chat messages")
            raise
        except json.JSONDecodeError:
            current_app.logger.exception("Incident chat message data is invalid")
            raise

        if not isinstance(messages, list):
            raise ValueError("Incident chat message data must be a list.")
        return messages

    @classmethod
    def _save(cls, messages):
        path = cls.file_path()
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8") as file:
                json.dump(messages, file, indent=2)
        except OSError:
            current_app.logger.exception("Could not save incident chat messages")
            raise

    @classmethod
    def get_for_unit(cls, incident_id, unit_name):
        return [
            message for message in cls._load()
            if message["incident_id"] == incident_id
            and message["unit_name"] == unit_name
        ]

    @classmethod
    def create(cls, incident_id, unit_name, body):
        body = body.strip()
        if not body or len(body) > cls.MAX_MESSAGE_LENGTH:
            raise ValueError("Incident messages must be 1 to 1000 characters.")

        message = {
            "incident_id": incident_id,
            "unit_name": unit_name,
            "sender": "Field Coordinator",
            "body": body,
            "sent_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        messages = cls._load()
        messages.append(message)
        cls._save(messages)
        return message
