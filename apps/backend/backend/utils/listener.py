"""
backend.utils.listener
"""

from functools import partial
from typing import Any, Callable, List, Tuple

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.listeners.email_token_generated import (
    listen_email_token_generated,
)
from backend.apps.admin.listeners.admin_changed import listen_admin_changed
from backend.apps.admin.listeners.blacklist_updated import (
    listen_blacklist_deleted,
)
from backend.apps.admin.listeners.blacklist_updated import (
    listen_blacklist_updated,
)
from backend.apps.admin.listeners.booking_status_updated import (
    listen_booking_status_updated,
)
from backend.apps.admin.listeners.payout_ready import listen_payout_ready
from backend.apps.calendar.listeners.event_status_change import (
    calendar_event_expired,
    calendar_event_paid,
)
from backend.apps.event.listeners.user_notifications_counter_changed import (
    user_notifications_counter_changed,
)
from backend.apps.event.listeners.task_queue_inserted import (
    send_messages,
)


DATABASE_PG_NOTIFY_EVENTS: List[Tuple[str, Callable]] = [
    ('admin_added', listen_admin_changed),
    ('admin_removed', listen_admin_changed),
    ('blacklist_deleted', listen_blacklist_deleted),
    ('blacklist_updated', listen_blacklist_updated),
    ('booking_expired', calendar_event_expired),
    ('booking_status_updated', listen_booking_status_updated),
    ('booking_passed', calendar_event_paid),
    ('email_token_generated', listen_email_token_generated),
    ('order_paid', calendar_event_paid),
    ('payout_ready', listen_payout_ready),
    ('task_queue_inserted', send_messages),
    ('user_notifications_counter_changed', user_notifications_counter_changed),
]


class DatabasePgNotifyListener:
    """
    Helper class to manage database `pg_notify` signals
    """

    _app: web.Application
    _conn: PoolConnectionProxy

    def __init__(self, conn: PoolConnectionProxy, **kwargs: Any) -> None:
        self._conn = conn
        if not conn:
            raise ValueError(
                f'Database connection is not provided for {self.__class__.__name__}'
            )

        self._app = kwargs.get('app')  # type: ignore

    async def add_listeners(self) -> None:
        """
        Add database connection listeners.
        """

        for event_name, handler in DATABASE_PG_NOTIFY_EVENTS:
            await self._conn.add_listener(
                event_name, partial(handler, app=self._app)
            )

    async def remove_listeners(self) -> None:
        """
        Remove all database connection listeners.
        """

        for event_name, handler in DATABASE_PG_NOTIFY_EVENTS:
            await self._conn.remove_listener(event_name, handler)
