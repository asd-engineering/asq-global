"""
backend.tests.event.test_listeners
"""

import json

import pytest

from backend.apps.event.listeners.user_notifications_counter_changed import (
    user_notifications_counter_changed,
)
from backend.apps.event.listeners.task_queue_inserted import send_messages
from backend.apps.event.types import EventNames


@pytest.mark.asyncio
class TestListeners:
    @pytest.mark.parametrize('has_payload', [True, False])
    async def test_user_notifications_counter_changed(
        self, db_protocol_rollback, has_payload, global_subscription_state
    ):
        conn = db_protocol_rollback.connection
        account = await conn.fetchrow(
            """
            select  a.account_id
            from    account a
            left join event_notification en on a.account_id = en.account_id
            where   en.account_id is null
            order by random()
            limit   1;
            """
        )
        assert account
        account_id = account['account_id']

        if has_payload:
            assert not global_subscription_state.notifications[account_id]

            payload = json.dumps(
                {
                    'account_id': account_id,
                    'counter': 10,
                }
            )
        else:
            payload = ''

        await user_notifications_counter_changed(
            conn=conn,
            pid=1234,
            channel=EventNames.USER_NOTIFICATIONS_COUNTER_CHANGED,
            payload=payload,
        )

        if has_payload:
            assert global_subscription_state.notifications[account_id] == 10

    @pytest.mark.parametrize(
        'test_case',
        [
            'has_payload',
            'no_task_queue_record',
            'no_app',
        ],
    )
    async def test_task_queue_inserted(
        self,
        db_connected_protocol,
        test_case,
        web_app,
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            if test_case != 'no_task_queue_record':
                task_id = await conn.fetchval(
                    """
                    insert into task_queue(event_name, payload)
                    select  'order_paid'
                    ,       json_build_object(
                                'task_id', 1
                            )
                    returning task_id;
                    """
                )
                assert task_id
            else:
                task_id = 999999

            payload = str(task_id)
            await send_messages(
                conn=conn,
                pid=1234,
                channel=EventNames.TASK_QUEUE_INSERTED,
                payload=json.dumps(payload),
                app=web_app if test_case != 'no_app' else None,
            )

        saved_task = web_app['nats'].task

        if test_case in ('no_task_queue_record', 'no_app'):
            assert not saved_task
        else:
            assert saved_task
            assert json.loads(saved_task)['task_kwargs']['payload'] == {
                'task_id': 1
            }
