"""
backend.apps.organisation_bank.extractors.extracted_organisation_bank_fields
"""

from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.organisation_bank.extractors.protocols import (
    ExtractedOrganisationBankFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedOrganisationBankFields(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedOrganisationBankFields
    ) -> ExtractedOrganisationBankFieldsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedOrganisationBankFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        bank_ascription = request.get('bank_ascription')
        iban = request.get('iban')

        try:
            return ExtractedOrganisationBankFieldsProtocol(
                bank_ascription=bank_ascription, iban=iban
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
