"""
backend.apps.space_category.signals.bulk_created
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.space_category.stores.protocols import (
    SpaceCategoriesProtocol,
)
from backend.reflow import Flowable


class BulkCreated(Flowable):
    """
    SpaceCategoriesProtocol ->
        ( BulkCreated ) -> GraphOutroProtocol
    """

    # Inputs
    _bulk_created_space_categories: SpaceCategoriesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            record.model_dump()
            for record in self._bulk_created_space_categories.space_categories
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
