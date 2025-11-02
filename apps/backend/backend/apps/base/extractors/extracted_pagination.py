"""
backend.apps.base.extractors.extracted_pagination
"""

from json import JSONDecodeError
from typing import Any, Dict

from backend.apps.base.protocols import GraphIntroProtocol, IntroProtocol
from backend.apps.base.extractors.protocols import ExtractedPaginationProtocol
from backend.apps.base.validators.models import PaginationModel
from backend.main import settings
from backend.reflow import Flowable


class ExtractedPagination(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedPagination
    ) -> ExtractedPaginationProtocol
    """

    _is_enabled: bool

    # Inputs
    _graph_intro: GraphIntroProtocol

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self._is_enabled = kwargs.get('is_enabled', True)

    async def output(self) -> ExtractedPaginationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context

        pagination: Dict[str, Any] = request.get(
            'pagination', {}
        ) or context.get('pagination', {})

        if not pagination:
            # If no pagination in request - apply default pagination
            pagination = {
                'is_enabled': self._is_enabled,
                'page': 1,
                'size': settings.PAGINATION_DEFAULT_PAGE_SIZE,
            }

        return ExtractedPaginationProtocol(
            pagination=PaginationModel(**pagination)
        )


class ExtractedPagination_(Flowable):
    """
    IntroProtocol -> ( ExtractedPagination_ ) -> ExtractedPaginationProtocol
    """

    _is_enabled: bool

    # Inputs
    _intro: IntroProtocol

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self._is_enabled = kwargs.get('is_enabled', True)

    async def output(self) -> ExtractedPaginationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            request = await self._intro.request.json()
        except (AttributeError, JSONDecodeError):
            request = {}

        pagination: Dict[str, Any] = request.get('pagination', {})

        if not pagination:
            # If no pagination in request - apply default pagination
            pagination = {
                'is_enabled': self._is_enabled,
                'page': 1,
                'size': settings.PAGINATION_DEFAULT_PAGE_SIZE,
            }

        return ExtractedPaginationProtocol(
            pagination=PaginationModel(**pagination)
        )
