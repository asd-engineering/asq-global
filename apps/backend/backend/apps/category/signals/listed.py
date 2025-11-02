"""
backend.apps.category.signals.listed
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.category.stores.protocols import CategoriesProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    CategoriesProtocol -> ( Listed ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _categories: CategoriesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = [
            record.model_dump() for record in self._categories.categories
        ]
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
