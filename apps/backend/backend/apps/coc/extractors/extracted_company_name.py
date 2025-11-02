"""
backend.apps.coc.extractors.extracted_company_name
"""

from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.coc.extractors.protocols import ExtractedCompanyNameProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedCompanyName(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedCompanyName ) -> ExtractedCompanyNameProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedCompanyNameProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        company_name = request.get('company_name')

        try:
            return ExtractedCompanyNameProtocol(company_name=company_name)
        except ValidationError as e:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='code_injection',
            ) from e
