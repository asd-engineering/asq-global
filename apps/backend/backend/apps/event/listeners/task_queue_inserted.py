"""
backend.apps.event.listeners.task_queue_inserted
"""

import json
from typing import Any, Dict, Union

from asyncpg.pool import PoolConnectionProxy

from backend.main.logging import logger


async def send_messages(
    conn: PoolConnectionProxy,
    pid: int,
    channel: str,
    payload: str,
    **kwargs: Any,
) -> None:
    """
    Get the task_queue record details and send the task to NATS
    """

    app = kwargs.get('app')
    if not app:
        return

    task_id = json.loads(payload)
    pool = app['pool']

    async with pool.acquire() as conn:
        try:
            task = await conn.fetchrow_b(
                """
                select  tq.*, e.email as is_email, e.sms as is_sms
                from    task_queue tq
                join    event e on e.event_name::text = tq.event_name::text
                where   tq.task_id = :task_id::int
                """,
                task_id=int(task_id),
            )
        except Exception as e:
            logger.error(
                f'Listener `send_messages`: Error while fetching task_queue record: {e}'
            )

    if not task:
        logger.info(
            f'Listener `send_messages`: No task_queue record found for task_id: {task_id}'
        )
        return

    event_name: str = task.get('event_name')
    task_payload: Union[Dict[str, Any], str, bytes] = task.get('payload')

    if isinstance(task_payload, str) or isinstance(task_payload, bytes):
        try:
            task_payload: Dict[str, Any] = json.loads(task_payload)
        except Exception as e:
            logger.error(
                f'Listener `send_messages`: Error while parsing task_queue payload: {e}'
            )
            return

    is_email: bool = task.get('is_email', False)
    is_sms: bool = task.get('is_sms', False)

    message_task_template = {
        'task': '',
        'task_args': (),
        'task_kwargs': {
            'event_name': '',
            'task_queue_id': 0,
            'payload': {},
        },
    }

    if not any([is_email, is_sms]):
        logger.info(
            'Listener `send_messages`: The received event is not an email or SMS'
        )
        return

    message_task = message_task_template.copy()
    message_task['task_kwargs']['event_name'] = event_name
    message_task['task_kwargs']['task_queue_id'] = task['task_id']
    message_task['task_kwargs']['payload'] = task_payload

    nats = app['nats']

    if is_email:
        message_task['task'] = 'send_email'
        logger.debug(f'Sending email with payload: {task_payload}')
        await nats.publish('message_job', json.dumps(message_task).encode())

    if is_sms:
        message_task['task'] = 'send_sms'
        logger.debug(f'Sending SMS with payload: {task_payload}')
        await nats.publish('message_job', json.dumps(message_task).encode())
