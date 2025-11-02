"""
backend.apps.slug.signals.read
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.slug.validators.protocols import (
    CompletedInstanceBySlugProtocol,
)
from backend.reflow import Flowable


class Read(Flowable):
    """
    CompletedInstanceBySlugProtocol -> ( Read ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _completed_instance: CompletedInstanceBySlugProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        record = self._completed_instance.record
        response_data = record.model_dump()
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
