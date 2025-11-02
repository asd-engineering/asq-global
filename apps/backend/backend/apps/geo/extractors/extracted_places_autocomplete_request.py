"""
backend.apps.geo.extractors.extracted_places_autocomplete_request
"""

from pydantic import ValidationError

from backend.apps.account.types import LocaleType
from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.geo.extractors.protocols import (
    ExtractedPlacesAutocompleteProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedPlacesAutocompleteRequest(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedPlacesAutocompleteRequest ) -> ExtractedPlacesAutocompleteProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedPlacesAutocompleteProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        autocomplete_request = (
            request.get('autocomplete_request')
            or context.get('autocomplete_request')
            or request.get('input', {}).get('autocomplete_request')
        )
        language = (
            request.get('language', LocaleType.NL.value)
            or context.get('language', LocaleType.NL.value)
            or request.get('input', {}).get('language', LocaleType.NL.value)
        )

        try:
            return ExtractedPlacesAutocompleteProtocol(
                autocomplete_request=autocomplete_request,
                language=language.upper(),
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
