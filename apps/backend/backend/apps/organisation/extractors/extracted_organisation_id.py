"""
backend.apps.organisation.extractors.extracted_organisation_id
"""

from backend.apps.base.protocols import GraphIntroProtocol, IntroProtocol
from backend.apps.organisation.extractors.protocols import (
    ExtractedOrganisationIdProtocol,
)
from backend.reflow import Flowable


class ExtractedOrganisationId_(Flowable):
    """
    IntroProtocol -> ( ExtractedOrganisationId_ ) -> ExtractedOrganisationIdProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedOrganisationIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        # first check the URL parameters of the GET request
        organisation_id = self._intro.request.match_info.get('organisation_id')

        if not organisation_id:
            # check the POST request body then
            try:
                request_body = await self._intro.request.json()
                organisation_id = request_body.get('organisation_id')
            except Exception:
                organisation_id = None

        return ExtractedOrganisationIdProtocol(organisation_id=organisation_id)


class ExtractedOrganisationId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedOrganisationId ) -> ExtractedOrganisationIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedOrganisationIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        organisation_id = (
            request.get('organisation_id')
            or context.get('organisation_id')
            or request.get('input', {}).get('organisation_id')
        )

        return ExtractedOrganisationIdProtocol(organisation_id=organisation_id)
