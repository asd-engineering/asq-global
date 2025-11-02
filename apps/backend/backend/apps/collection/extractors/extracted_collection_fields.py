"""
backend.apps.collection.extractors.extracted_collection_fields
"""

from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionFieldsProtocol,
)
from backend.apps.collection.validators.models import CollectionInputModel
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedCollectionFields(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedCollectionFields ) -> ExtractedCollectionFieldsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedCollectionFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        fields = self._graph_intro.request.get('input', {})

        try:
            return ExtractedCollectionFieldsProtocol(
                collection_fields=CollectionInputModel(**fields)
            )
        except ValidationError as exc:
            # raise an error if the validation of the `image_id` field failed
            errors = exc.errors()
            for error in errors:
                failed_fields = error.get('loc')
                error_type = error.get('type')
                if 'image_id' in failed_fields and error_type == 'missing':
                    raise exceptions.RequestDataError(
                        error_type=exceptions.ErrorTypes.VALIDATION,
                        entity=self.__class__.__name__,
                        error_key='collection_logo.missing',
                        error_text=str(exc),
                    ) from exc
                if 'code_injection' in error.get('msg'):
                    raise exceptions.JsonBadRequest(
                        error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                        entity=self.__class__.__name__,
                        error_key=error.get('msg'),
                        error_text=str(exc),
                    ) from exc
            raise exc
