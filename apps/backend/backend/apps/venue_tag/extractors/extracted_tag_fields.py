"""
backend.apps.venue_tag.extractors.extracted_tag_fields
"""

from pydantic import ValidationError

from backend.apps.venue_tag.extractors.protocols import (
    ExtractedTagFieldsProtocol,
)
from backend.apps.venue_tag.validators.models import TagFieldsModel
from backend.reflow import Flowable
from backend.apps.base.protocols import GraphIntroProtocol
from backend.utils import exceptions


class ExtractedTagFields(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedTagFields
    ) -> ExtractedTagFieldsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedTagFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context

        tag_name_nl = request.get('tag_name_nl') or context.get('tag_name_nl')
        tag_name_en = request.get('tag_name_en') or context.get('tag_name_en')
        tag_importance = request.get('tag_importance') or context.get(
            'tag_importance'
        )

        try:
            return ExtractedTagFieldsProtocol(
                tag_fields=TagFieldsModel(
                    tag_name_nl=tag_name_nl,
                    tag_name_en=tag_name_en,
                    tag_importance=tag_importance,
                )
            )
        except ValidationError as exc:
            errors = exc.errors()
            for error in errors:
                if 'code_injection' in error.get('msg'):
                    raise exceptions.JsonBadRequest(
                        error_type=exceptions.ErrorTypes.VALIDATION,
                        entity=self.__class__.__name__,
                        error_key='code_injection',
                    ) from exc
                raise exc
            raise exc
