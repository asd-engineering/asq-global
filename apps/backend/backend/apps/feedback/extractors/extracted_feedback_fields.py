"""
backend.apps.feedback.extractors.extracted_feedback_fields
"""

from pydantic import ValidationError

from backend.apps.feedback.extractors.protocols import (
    ExtractedFeedbackFieldsProtocol,
    ExtractedFeedbackUpdateFieldsProtocol,
)
from backend.apps.feedback.validators.models import (
    FeedbackFieldsModel,
    FeedbackUpdateFieldsModel,
)
from backend.reflow import Flowable
from backend.apps.base.protocols import GraphIntroProtocol
from backend.utils import exceptions


class ExtractedFeedbackFields(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedFeedbackFields
    ) -> ExtractedFeedbackFieldsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedFeedbackFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context

        fields = {
            'user_name': request.get('user_name') or context.get('user_name'),
            'user_company_name': request.get('user_company_name')
            or context.get('user_company_name'),
            'user_company_position': request.get('user_company_position')
            or context.get('user_company_position'),
            'user_role': request.get('user_role') or context.get('user_role'),
            'feedback': request.get('feedback') or context.get('feedback'),
        }

        try:
            return ExtractedFeedbackFieldsProtocol(
                feedback_fields=FeedbackFieldsModel(**fields)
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


class ExtractedFeedbackUpdateFields(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedFeedbackUpdateFields
    ) -> ExtractedFeedbackUpdateFieldsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedFeedbackUpdateFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context

        fields = {
            'user_name': request.get('user_name') or context.get('user_name'),
            'user_company_name': request.get('user_company_name')
            or context.get('user_company_name'),
            'user_company_position': request.get('user_company_position')
            or context.get('user_company_position'),
            'user_role': request.get('user_role') or context.get('user_role'),
            'feedback': request.get('feedback') or context.get('feedback'),
            'is_avatar_changed': request.get('is_avatar_changed', False)
            or context.get('is_avatar_changed', False),
        }

        try:
            return ExtractedFeedbackUpdateFieldsProtocol(
                feedback_fields=FeedbackUpdateFieldsModel(**fields)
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
