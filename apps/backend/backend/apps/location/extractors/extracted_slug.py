"""
backend.apps.location.extractors.extracted_slug
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.location.extractors.protocols import (
    ExtractedSeoEntitySlugProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedSeoEntitySlug(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedSeoEntitySlug ) -> ExtractedSeoEntitySlugProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedSeoEntitySlugProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        slug = (
            request.get('slug')
            or request.get('seo_entity_slug')
            or context.get('slug')
            or request.get('input', {}).get('slug')
        )

        try:
            return ExtractedSeoEntitySlugProtocol(slug=slug)
        except ValueError as exc:
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'slug': slug},
                error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
            ) from exc
