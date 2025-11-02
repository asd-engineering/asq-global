"""
backend.apps.slug.validators.completed_instance_by_slug
"""

from backend.apps.space.stores.protocols import SpaceProtocol
from backend.apps.slug.validators.protocols import (
    CompletedInstanceBySlugProtocol,
)
from backend.apps.venue.stores.protocols import VenueProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class CompletedInstanceBySlug(Flowable):
    """
    SpaceProtocol |
    VenueProtocol |
       ( CompletedInstanceBySlug ) -> CompletedInstanceBySlugProtocol
    """

    # Inputs
    _space: SpaceProtocol
    _venue: VenueProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return hasattr(self, '_space') or hasattr(self, '_venue')

    async def output(self) -> CompletedInstanceBySlugProtocol:
        """
        Producing strongly typed output for other step-components
        """

        has_space = hasattr(self, '_space') and self._space.space
        has_venue = hasattr(self, '_venue')

        if has_space:
            record = self._space.space
        elif has_venue:
            record = self._venue.venue
        else:
            record = None

        if record is not None:
            return CompletedInstanceBySlugProtocol(record=record)

        # Otherwise
        raise exceptions.NotFoundError(entity='space')
