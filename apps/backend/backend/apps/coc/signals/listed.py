"""
backend.apps.coc.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.coc.stores.protocols import MatchingKvKCompaniesProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    MatchingKvKCompaniesProtocol -> (
        Listed
    ) -> GraphOutroProtocol
    """

    # Inputs
    _matching_kvk_companies: MatchingKvKCompaniesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            company.model_dump()
            for company in self._matching_kvk_companies.kvk_companies
        ]

        return GraphOutroProtocol(response=response, is_ready=True)
