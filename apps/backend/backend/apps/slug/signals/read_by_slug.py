"""
backend.apps.slug.signals.read_by_slug
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.slug.validators.protocols import (
    CompletedInstanceBySlugProtocol,
)
from backend.reflow import Flowable


class ReadBySlug(Flowable):
    """
    CompletedInstanceBySlugProtocol -> ( ReadBySlug ) -> GraphOutroProtocol
    """

    # Inputs
    _completed_instance: CompletedInstanceBySlugProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """
        response = self._completed_instance.record.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
