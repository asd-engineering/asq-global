"""
backend.apps.venue.signals.read_
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.venue.stores.protocols import VenueProtocol
from backend.reflow import Flowable


class Read_(Flowable):
    """
    VenueProtocol -> ( Read_ ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _venue: VenueProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = self._venue.venue.model_dump()
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
