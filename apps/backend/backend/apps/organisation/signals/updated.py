"""
backend.apps.organisation.signals.updated
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.reflow import Flowable


class Updated_(Flowable):
    """
    OrganisationProtocol -> ( Updated_ ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _completed_organisation: OrganisationProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = self._completed_organisation.organisation.model_dump()
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
