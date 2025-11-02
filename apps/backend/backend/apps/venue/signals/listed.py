"""
backend.apps.venue.signals.listed
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol, GraphOutroProtocol
from backend.apps.venue.stores.protocols import VenuesProtocol
from backend.reflow import Flowable


class Listed_(Flowable):
    """
    VenuesProtocol -> ( Listed ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _all_venues: VenuesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = [
            record.model_dump() for record in self._all_venues.venues
        ]
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)


class Listed(Flowable):
    """
    VenuesProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _venues: VenuesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [venue.model_dump() for venue in self._venues.venues]
        return GraphOutroProtocol(response=response, is_ready=True)
