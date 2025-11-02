"""
backend.apps.admin.listeners.booking_status_updated
"""

import json
from _socket import AF_INET
from datetime import datetime
from typing import Any

from aiohttp import ClientSession, TCPConnector
from asyncpg.pool import PoolConnectionProxy

from backend.apps.analytics.types import AnalyticsEventType
from backend.main import logger, settings
from backend.utils.graphql_subscription_state import GraphQLSubscriptionState


async def listen_booking_status_updated(
    conn: PoolConnectionProxy,
    pid: int,
    channel: str,
    payload: str,
    **kwargs: Any,
) -> None:
    """
    Booking status update listener. Reacts on postgres event: `booking_status_updated`.

    1) A notification gets posted to Zapier webhook when certain booking status occurs. From Zapier the payload gets
    posted to Slack.

    2) When the booking status is changed, it sets the booking details to the global GraphQL subscriptions
    state.
    """

    if not payload:
        logger.debug('No payload for `booking_status_updated` listener')
        return

    booking = json.loads(payload)
    event_type = AnalyticsEventType.BOOKING_STATUS_UPDATED.value

    if (
        booking
        and booking.get('booking_status') == 'PENDING'
        and booking.get('order_state') == 'PAYMENT_PENDING'
        and booking.get('is_afterpay')
    ):
        booking['booking_status'] = 'CONFIRMED'
        booking['order_state'] = 'CONFIRMED'

    logger.debug(booking)

    analytics_data = {
        'env': 'PRODUCTION'
        if settings.ENVIRONMENT == 'verhuur'
        else 'DEVELOP',
        'event_type': event_type,
        'ts': f'{datetime.now():%Y-%m-%d %H:%M:%S}',
        'booking': booking,
    }
    analytics_webhook_url = settings.ZAPIER_EVENT_WEBHOOKS.get(event_type)

    if analytics_webhook_url and not settings.MOCK_ZAPIER_RESPONSE:
        try:
            async with ClientSession(
                connector=TCPConnector(
                    use_dns_cache=True, family=AF_INET, verify_ssl=False
                ),
            ) as session:
                async with session.post(
                    url=analytics_webhook_url,
                    json=analytics_data,
                ) as response:
                    """
                    Zapier response example:
                    {
                        "id": "ec22d92d-ab33-4a5c-9ca3-7fef29b93cb9",
                        "request_id": "6274f9b9-b1bf-4c67-86f1-755b3631e670",
                        "attempt": "6274f9b9-b1bf-4c67-86f1-755b3631e670",
                        "status": "success"
                    }
                    """

                    response_json = await response.json()
                    logger.info(
                        'Analytics data has been successfully pushed to Zapier'
                    )
                    logger.info(response_json)
        except Exception as exc:
            logger.warning('Booking status updated listener raised an error')
            logger.warning(exc)

    logger.debug('Analytics disabled.')
    logger.debug(booking)

    if booking_id := booking.get('booking_id'):
        GraphQLSubscriptionState().bookings[int(booking_id)] = booking
