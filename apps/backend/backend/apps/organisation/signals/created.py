"""
backend.apps.organisation.signals.created
"""

import http

from aiohttp import web

from backend.apps.account_organisation.stores.protocols import (
    AccountOrganisationRoleProtocol,
)
from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.apps.organisation_reliability_rating.stores.protocols import (
    OrganisationRatingProtocol,
)
from backend.reflow import Flowable


class Created(Flowable):
    """
    OrganisationProtocol |
    AccountOrganisationRoleProtocol |
    AnalyticsWebhookProtocol |
    OrganisationRatingProtocol -> ( Created ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.CREATED

    # Inputs
    _account_organisation_role: AccountOrganisationRoleProtocol
    _analytics: AnalyticsWebhookProtocol
    _organisation: OrganisationProtocol
    _organisation_rating: OrganisationRatingProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = self._organisation.organisation.model_dump()
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
