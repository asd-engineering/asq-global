"""
backend.apps.booking.signals.space_booking_created
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.booking.validators.protocols import (
    CompletedCreatedSpaceBookingProtocol,
)
from backend.reflow import Flowable


class SpaceBookingCreated(Flowable):
    """
    CompletedCreatedSpaceBookingProtocol -> ( SpaceBookingCreated ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.CREATED

    # Inputs
    _completed_created_booking: CompletedCreatedSpaceBookingProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """
        return (
            super().is_active()
            and self._completed_created_booking.order is not None
            and bool(self._completed_created_booking.order_items)
        )

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = self._completed_created_booking.booking.model_dump()
        response_data['order_items'] = [
            order_item.model_dump()
            for order_item in self._completed_created_booking.order_items
        ]
        response = web.json_response(
            response_data,
            status=self.STATUS_CODE,
        )

        return OutroProtocol(response=response, is_ready=True)
