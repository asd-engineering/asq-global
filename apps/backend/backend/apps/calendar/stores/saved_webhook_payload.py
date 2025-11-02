"""
backend.apps.calendar.stores.saved_webhook_payload
"""

import json
import time

from backend.apps.calendar.stores.protocols import (
    CalendarEventsProtocol,
    WebhookPayloadProtocol,
)
from backend.main import logger
from backend.reflow import Flowable


class SavedWebhookPayload(Flowable):
    """
    CalendarEventsProtocol -> (
        SavedWebhookPayload
    ) -> WebhookPayloadProtocol
    """

    # Inputs
    _calendar_events: CalendarEventsProtocol

    async def output(self) -> WebhookPayloadProtocol:
        """
        Producing strongly typed output for other step-components
        """

        is_saved = False
        calendar_events = self._calendar_events.calendar_events

        if not calendar_events:
            return WebhookPayloadProtocol(
                is_saved=is_saved, calendar_events=calendar_events
            )

        cache = self._request.app['redis']
        # get current timestamp
        timestamp = int(time.time())
        cache_key = f'calendar_webhook_payload_{timestamp}'
        events_to_be_cached = []
        for event in calendar_events:
            _event = event.model_dump()
            _event['start'] = f"{_event['start']:%d-%m-%YT%H:%M:%S%z}"
            _event['end'] = f"{_event['end']:%d-%m-%YT%H:%M:%S%z}"
            _event['created'] = f"{_event['created']:%d-%m-%YT%H:%M:%S%z}"
            _event['updated'] = f"{_event['updated']:%d-%m-%YT%H:%M:%S%z}"
            events_to_be_cached.append(_event)

        try:
            await cache.set(cache_key, json.dumps(events_to_be_cached))
            await cache.expire(cache_key, 1209600)  # keep keys for 14 days
        except Exception as exc:
            logger.error(
                f'Error saving calendar webhook payload to cache\n'
                f'Events: {events_to_be_cached}\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
        else:
            is_saved = True

        return WebhookPayloadProtocol(
            is_saved=is_saved, calendar_events=calendar_events
        )
