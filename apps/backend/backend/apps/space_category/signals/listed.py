"""
backend.apps.space_category.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.space_category.stores.protocols import (
    SpaceCategoriesProtocol,
)
from backend.reflow import Flowable


class Listed(Flowable):
    """
    SpaceCategoriesProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _all_space_categories: SpaceCategoriesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = [
            record.model_dump()
            for record in self._all_space_categories.space_categories
        ]
        return GraphOutroProtocol(response=response_data, is_ready=True)
