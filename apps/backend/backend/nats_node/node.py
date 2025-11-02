"""
backend.apps.nats_node.node
"""

import enum
import json
import sys
from typing import Optional

import nats
from aiohttp import web
from nats.aio.client import Client

from backend.main import settings
from backend.main.logging import logger


class NatsEventType(enum.Enum):
    """
    Types of the NATS events
    """

    JOB_RESPONSE = 'job_response'

    @classmethod
    def has_value(cls, value) -> bool:
        """
        Check if given string is a member of the NatsEventType
        """

        return value in cls._value2member_map_


class NatsNode:
    app: web.Application
    node: Optional[Client]

    def __init__(self, app) -> None:
        self.app = app
        self.node = None

    async def start(self) -> Client:
        """
        Start NATS node.
        """

        connection_url = f'nats://{settings.NATS_HOST}:{settings.NATS_PORT}'

        try:
            nats_node = await nats.connect(connection_url)
        except Exception as exc:
            logger.error(
                f'NATS node failed to establish the connection with {connection_url}'
            )
            logger.error(exc)
            sys.exit(1)
        else:
            self.node = nats_node
            logger.info(
                f'NATS node successfully connected to {connection_url}'
            )

            # async subscriber via coroutine
            await nats_node.subscribe('job_response', cb=self.message_handler)
            logger.info(
                'NATS node successfully subscribed to "job_response" topic'
            )
            return nats_node

    async def message_handler(self, msg) -> None:
        """
        Callback handler for the incoming NATS messages.

        Postmark API response example:
        {
            "To": "admin@asq.global",
            "SubmittedAt": "2022-11-22T21:20:45.9234081Z",
            "MessageID": "d1dc07f8-c0f8-4cf8-9db5-68876bde4ed3",
            "ErrorCode": 0,
            "Message": "OK"
        }
        """

        subject = msg.subject
        data = msg.data.decode()
        data_json = json.loads(data)

        if subject and data_json and NatsEventType.has_value(subject):
            recipient_email = data_json.get('To', '')
            message_id = data_json.get('MessageID', '')
            logger.debug(
                f'Message with ID: {message_id} is sent to {recipient_email}'
            )
        else:
            logger.warning(f'Bad incoming message type or format: {msg}')
