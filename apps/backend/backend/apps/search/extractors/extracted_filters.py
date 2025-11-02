"""
backend.apps.search.extractors.extracted_filters
"""

from json import JSONDecodeError

from backend.apps.base.protocols import IntroProtocol
from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.validators.models import FiltersModel
from backend.reflow import Flowable


class ExtractedFilters(Flowable):
    """
    IntroProtocol -> ( ExtractedFilters ) -> ExtractedFiltersProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedFiltersProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            request_body = await self._intro.request.json()
        except (AttributeError, TypeError, JSONDecodeError):
            request_body = {}

        filters = request_body.get('filters', {})
        return ExtractedFiltersProtocol(filters=FiltersModel(**filters))
