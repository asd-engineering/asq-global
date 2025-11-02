"""
app.nats_node.node
"""

import enum
import sys

import nats
from nats.aio.client import Client

from app.logger import logger
from app.settings import settings


class NatsEventType(enum.Enum):
    """
    Types of the NATS events
    """

    MESSAGE_JOB = 'message_job'


class NatsNode:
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
            logger.info(f'NATS node successfully connected to {connection_url}')
            return nats_node
