"""
backend.apps.venue_feature.signals.bulk_updated
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.venue_feature.stores.protocols import (
    BulkDeletedVenueFeaturesProtocol,
)
from backend.reflow import Flowable


class BulkUpdated(Flowable):
    """
    BulkDeletedVenueFeaturesProtocol -> ( BulkUpdated )
        -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.NO_CONTENT

    # Inputs
    _bulk_deleted_venue_features: BulkDeletedVenueFeaturesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if self._bulk_deleted_venue_features.are_deleted:
            response = web.json_response(status=self.STATUS_CODE)
            return OutroProtocol(response=response, is_ready=True)

        return OutroProtocol(response=None, is_ready=False)
