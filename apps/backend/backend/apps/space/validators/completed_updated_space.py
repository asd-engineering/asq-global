"""
backend.apps.space.validators.completed_updated_space
"""

from backend.apps.calendar.stores.protocols import CalendarProtocol
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.apps.space_category.stores.protocols import (
    SpaceCategoriesProtocol,
)
from backend.reflow import Flowable


class CompletedUpdatedSpace(Flowable):
    """
    SpaceProtocol |
    SpaceCategoriesProtocol |
    CalendarProtocol -> (
        CompletedSpaceUpdate
    ) -> SpaceProtocol
    """

    # Inputs
    _calendar: CalendarProtocol
    _updated_space: SpaceProtocol
    _updated_space_categories: SpaceCategoriesProtocol

    async def output(self) -> SpaceProtocol:
        """
        Producing strongly typed output for other step-components
        """

        return SpaceProtocol(space=self._updated_space.space)
