"""
backend.apps.calendar.signals.updated
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.calendar.stores.protocols import (
    CalendarEventsProtocol,
    WebhookPayloadProtocol,
)
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.reflow import Flowable


class Updated(Flowable):
    """
    SpacesAvailabilityProtocol |
    WebhookPayloadProtocol |
    CalendarEventsProtocol -> ( Updated ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _calendar_availability: SpacesAvailabilityProtocol
    _calendar_events: CalendarEventsProtocol
    _webhook_payload: WebhookPayloadProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = {'status': 'OK'}
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
