"""
backend.utils.graphql_subscription_state
"""

from typing import Optional, Any, Dict

from aiohttp import web


class GraphQLSubscriptionStateMeta(type):
    """
    Metaclass for GraphQLSubscriptionState
    """

    _instance: Optional['GraphQLSubscriptionState'] = None

    def __call__(self, *args: Any, **kwargs: Any) -> 'GraphQLSubscriptionState':  # type: ignore # noqa: B902
        if self._instance is None:
            self._instance = super().__call__(*args, **kwargs)
        return self._instance


class GraphQLSubscriptionState(metaclass=GraphQLSubscriptionStateMeta):
    """
    Singleton for GraphQL subscriptions state
    """

    _bookings: Dict[int, Any]
    _notifications: Dict[int, int]

    def __init__(self) -> None:
        self._bookings = {}
        self._notifications = {}

    @property
    def bookings(self) -> Dict[int, Any]:
        """Getter for `bookings` attribute"""
        return self._bookings

    @property
    def notifications(self) -> Dict[int, int]:
        """Getter for `bookings` attribute"""
        return self._notifications

    async def populate(self, app: web.Application) -> None:
        """
        Populate singleton with the initial data from the database.
        """

        if conn := app.get('PERSISTENT_DB_CONNECTION'):
            account_notifications = await conn.fetch_b(
                """
                select  a.account_id
                ,		count(en.event_notification_id) as notifications_count
                from    account a
                left join event_notification en on en.account_id = a.account_id
                and		not en.is_read
                and		not en.is_deleted
                group by a.account_id;
                """
            )
            for notification in account_notifications:
                account_id = notification.get('account_id')
                self.notifications[int(account_id)] = notification.get(
                    'notifications_count', 0
                )

            bookings = await conn.fetch_b(
                """
                select  b.booking_id
                ,       b.booking_status
                ,       o.order_state
                from    booking b
                join    "order" o on b.booking_id = o.booking_id;
                """
            )
            for booking in bookings:
                booking_id = booking.get('booking_id')
                self.bookings[int(booking_id)] = {
                    'booking_id': int(booking_id),
                    'booking_status': booking.get('booking_status'),
                    'order': {'order_state': booking.get('order_state')},
                }
