"""
backend.apps.organisation.signals.read
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.reflow import Flowable


class Read_(Flowable):
    """
    OrganisationProtocol -> ( Read_ ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _organisation: OrganisationProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        organisation = self._organisation.organisation
        response_data = organisation.model_dump() if organisation else {}
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
