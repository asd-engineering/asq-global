"""
backend.apps.calendar.listeners.event_status_change
"""

import functools
import json
from typing import Any

import asyncio
from asyncpg.pool import PoolConnectionProxy
from dateutil import parser

from pycronofy import Client

from backend.apps.calendar.stores.calendar_client import decipher_token
from backend.main import logger, settings


async def calendar_event_expired(
    conn: PoolConnectionProxy,
    pid: int,
    channel: str,
    payload: str,
    **kwargs: Any,
) -> None:
    """
    Expired calendar events handler. Reacts to the postgres event: `booking_expired`.
    When the booking reservation gets expired the handler calls for all the related calendar events,
    finds the booking related event and deletes it.
    """

    error_message = 'Calendar event update failed'
    loop = asyncio.get_event_loop()

    if not payload:
        return

    synchronized_calendars = json.loads(payload)

    for calendar in synchronized_calendars:
        access_token = decipher_token(calendar.get('access_token'))
        refresh_token = decipher_token(calendar.get('refresh_token'))
        token_expiration = calendar.get('expires_in')
        booking_hash = calendar.get('booking_hash')
        calendar_id = calendar.get('calendar_id')

        if not all(
            [
                access_token,
                refresh_token,
                token_expiration,
                booking_hash,
                calendar_id,
            ]
        ):
            logger.warning(error_message)
            return

        client = Client(
            client_id=settings.CRONOFY_CLIENT_ID,
            client_secret=settings.CRONOFY_CLIENT_SECRET,
            data_center=settings.CRONOFY_DATA_CENTER or 'de',
            access_token=access_token,
            refresh_token=refresh_token,
            token_expiration=parser.parse(token_expiration),
        )

        if client.is_authorization_expired():
            client.refresh_authorization()

        try:
            paginated_events = await loop.run_in_executor(
                None,
                functools.partial(
                    client.read_events,
                    include_deleted=False,
                    calendar_ids=(calendar_id,),
                ),
            )
            all_calendar_events = paginated_events.all()
        except Exception as exc:
            logger.warning(error_message)
            logger.warning(exc)
            return

        for event in all_calendar_events:
            event_id = event.get('event_id')

            if event_id == booking_hash:
                try:
                    client.delete_event(
                        calendar_id=calendar_id, event_id=event_id
                    )
                except Exception as exc:
                    logger.warning(error_message)
                    logger.warning(exc)


async def calendar_event_paid(
    conn: PoolConnectionProxy,
    pid: int,
    channel: str,
    payload: str,
    **kwargs: Any,
) -> None:
    """
    Paid calendar events handler. Reacts to the postgres event: `order_paid`.
    When the booking reservation gets successfully paid the handler calls for all the related calendar events,
    finds the booking related event and updates its status.
    """

    error_message = 'Calendar event update failed'
    loop = asyncio.get_event_loop()

    if not payload:
        return

    synchronized_calendars = json.loads(payload)

    for calendar in synchronized_calendars:
        access_token = decipher_token(calendar.get('access_token'))
        refresh_token = decipher_token(calendar.get('refresh_token'))
        token_expiration = calendar.get('expires_in')
        booking_hash = calendar.get('booking_hash')
        meeting_name = calendar.get('meeting_name')
        calendar_id = calendar.get('calendar_id')

        if not all(
            [
                access_token,
                refresh_token,
                token_expiration,
                booking_hash,
                calendar_id,
            ]
        ):
            logger.warning(error_message)
            return

        client = Client(
            client_id=settings.CRONOFY_CLIENT_ID,
            client_secret=settings.CRONOFY_CLIENT_SECRET,
            data_center=settings.CRONOFY_DATA_CENTER or 'de',
            access_token=access_token,
            refresh_token=refresh_token,
            token_expiration=parser.parse(token_expiration),
        )

        if client.is_authorization_expired():
            client.refresh_authorization()

        try:
            paginated_events = await loop.run_in_executor(
                None,
                functools.partial(
                    client.read_events,
                    include_deleted=False,
                    calendar_ids=(calendar_id,),
                ),
            )
            all_calendar_events = paginated_events.all()
        except Exception as exc:
            logger.warning(error_message)
            logger.warning(exc)
            return

        for event in all_calendar_events:
            event_id = event.get('event_id')

            if event_id == booking_hash:
                updated_event = {
                    'event_id': event_id,
                    'summary': meeting_name,
                    'description': event['description'],
                    'start': event['start'],
                    'end': event['end'],
                }
                try:
                    client.upsert_event(
                        calendar_id=calendar_id, event=updated_event
                    )
                except Exception as exc:
                    logger.warning(error_message)
                    logger.warning(exc)
