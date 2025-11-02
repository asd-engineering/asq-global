"""
backend.apps.event.signals.read
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.event.stores.protocols import TaskQueueProtocol
from backend.reflow import Flowable


class Read(Flowable):
    """
    TaskQueueProtocol -> ( Read ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _task_queue: TaskQueueProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = web.json_response({}, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
