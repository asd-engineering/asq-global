"""
backend.apps.label.signals.listed
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.label.stores.protocols import LabelsProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    LabelsProtocol -> ( Listed ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _labels: LabelsProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = [record.model_dump() for record in self._labels.labels]
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
