"""
backend.apps.admin.listeners.payout_ready
"""

import json
from _socket import AF_INET
from datetime import datetime
from typing import Any

from aiohttp import ClientSession, TCPConnector
from asyncpg.pool import PoolConnectionProxy

from backend.apps.analytics.types import AnalyticsEventType
from backend.main import logger, settings


async def listen_payout_ready(
    conn: PoolConnectionProxy,
    pid: int,
    channel: str,
    payload: str,
    **kwargs: Any,
) -> None:
    """
    Booking payout readiness listener. Reacts on postgres event: `payout_ready`.

    A notification gets posted to Zapier webhook when certain booking is ready for payout.
    From Zapier the payload is posted to Slack.
    state.
    """

    if not payload:
        logger.debug('No payload for `payout_ready` listener')
        return

    payout = json.loads(payload)
    event_type = AnalyticsEventType.PAYOUT_READY.value

    logger.debug(payout)

    analytics_data = {
        'env': 'PRODUCTION'
        if settings.ENVIRONMENT == 'verhuur'
        else 'DEVELOP',
        'event_type': event_type,
        'ts': f'{datetime.now():%Y-%m-%d %H:%M:%S}',
        'payout': payout,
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
            logger.warning('Payout ready listener raised an error')
            logger.warning(exc)
    else:
        logger.debug('Analytics disabled.')
        logger.debug(analytics_data)
