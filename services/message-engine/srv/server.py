"""
server
"""

import asyncio
import contextlib
import enum
import json
from typing import Any, Dict, Optional

import nats
from nats.aio.client import Client

from base import settings
from base.logging import logger
from nats_node.transports import EmailSender, SMSSender
from template_engine.template_engine import TemplateEngine


class NatsEventType(enum.Enum):
    """
    Types of the NATS events
    """

    MESSAGE_JOB = 'message_job'

    @classmethod
    def has_value(cls, value) -> bool:
        """
        Check if given string is a member of the NatsEventType
        """

        return value in cls._value2member_map_


class NatsNode:
    _event_resolution_map: Dict[NatsEventType, Any]
    _node: Optional[Client]
    _task_executors_map: Dict[str, Any]

    def __init__(self) -> None:
        self._event_resolution_map = {
            NatsEventType.MESSAGE_JOB: self._execute_message_job
        }
        self._node = None
        self._task_executors_map = {
            'send_email': EmailSender,
            'send_sms': SMSSender,
        }

    def start(self) -> None:
        """
        Start NATS node in the infinite loop.
        """

        with contextlib.suppress(KeyboardInterrupt):
            asyncio.get_event_loop().run_until_complete(self._start())
            asyncio.get_event_loop().run_forever()

    async def _start(self) -> None:
        """
        Execute NATS node connection and subscribe to the allowed subjects (topics) from the receiver.
        """

        connection_url: str = f'nats://{settings.NATS_HOST}:{settings.NATS_PORT}'

        try:
            self._node = await nats.connect([connection_url])
        except Exception as exc:
            logger.error(
                f'NATS node failed to establish the connection with {connection_url}'
            )
            logger.error(exc)
            raise ConnectionRefusedError from exc
        else:
            logger.info(f'NATS node successfully connected to {connection_url}')

        # async subscriber via coroutine
        await self._node.subscribe('message_job', cb=self.incoming_message_handler)
        logger.info('NATS node successfully subscribed to "message_job" topic')

    async def incoming_message_handler(self, msg) -> None:
        """
        Callback handler for the incoming NATS messages.
        """

        try:
            subject = msg.subject
            data = msg.data.decode()
            data_json = json.loads(data)
        except Exception as exc:
            logger.warning(f'Failed to process the incoming message: {msg}')
            logger.debug(exc)
            return

        if subject and data_json and NatsEventType.has_value(subject):
            if event_executor := self._event_resolution_map.get(NatsEventType(subject)):
                await event_executor(data_json)
        else:
            logger.warning(f'Bad incoming message type or format: {msg}')

    async def _execute_message_job(self, payload: Dict[str, Any]) -> None:
        """
        Send email or SMS.
        """

        task: str = payload.get('task', '')
        task_args = payload.get('task_args') or ()
        task_kwargs = payload.get('task_kwargs') or {}

        logger.info(f'Executing the task: {payload}')

        if transport := self._task_executors_map.get(task):
            job_response = await transport().send(*task_args, **task_kwargs)
            logger.debug(f'Send job response: {job_response}')
            if job_response and self._node:
                await self._node.publish(
                    'job_response', json.dumps(job_response).encode()
                )


async def _shutdown_all_tasks() -> None:
    """
    Cleanup tasks tied to the service shutdown.
    """

    tasks_ = [
        task for task in asyncio.all_tasks() if task is not asyncio.current_task()
    ]

    for task in tasks_:
        task.cancel()

    await asyncio.gather(*tasks_, return_exceptions=True)


if __name__ == '__main__':
    loop = asyncio.get_event_loop()

    try:
        # template engine instance initialization
        TemplateEngine().configure()

        # nats node initialization
        NatsNode().start()
    finally:
        loop.run_until_complete(_shutdown_all_tasks())
        logger.info('NATS node is successfully killed')

        loop.stop()
        loop.close()
