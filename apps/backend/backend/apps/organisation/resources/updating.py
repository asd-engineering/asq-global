"""
backend.apps.organisation.updating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.coc.extractors.extracted_kvk_id import ExtractedKvkId
from backend.apps.coc.stores.specific_coc_record import SpecificCocRecord

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.geo.extractors.extracted_google_session_token import (
    ExtractedGoogleSessionToken_,
)
from backend.apps.geo.extractors.extracted_places_ids import ExtractedPlacesIds
from backend.apps.geo.stores.fetched_places_info import FetchedPlacesInfo
from backend.apps.geo.stores.saved_place import SavedPlace
from backend.apps.geo.stores.saved_finance_place import SavedFinancePlace
from backend.apps.organisation.signals.updated import Updated_
from backend.apps.organisation.extractors.extracted_organisation_fields import (
    ExtractedOrganisationFields,
)
from backend.apps.organisation.stores.updated_organisation import (
    UpdatedOrganisation,
)
from backend.apps.organisation.validators.completed_update_organisation import (
    CompletedUpdateOrganisation,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.views import action


class Updating:
    """
    Mixin which adds an action to update an organisation
    """

    @action(r'organisation/private/', 'PATCH', permissions=IsAuthenticated)
    async def update_private_organisation(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for update private organisation
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._organisation_updating_flow(
                connection, request, is_public=False
            ).resolved(intro),
            request.app['pool'],
            global_transaction=True,
        )

        if outro.is_ready and outro.response is not None:
            return outro.response

        # Otherwise
        raise exceptions.ProcessingError(
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity=self.__class__.__name__,
            error_text=f'{self.__class__.__name__} flow is not completed',
        )

    @action(r'organisation/public/', 'PATCH', permissions=IsAuthenticated)
    async def update_public_organisation(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for updating public organisation
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._organisation_updating_flow(
                connection, request, is_public=True
            ).resolved(intro),
            request.app['pool'],
            global_transaction=True,
        )

        if outro.is_ready and outro.response is not None:
            return outro.response

        # Otherwise
        raise exceptions.ProcessingError(
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity=self.__class__.__name__,
            error_text=f'{self.__class__.__name__} flow is not completed',
        )

    @staticmethod
    def _organisation_updating_flow(
        connection: PoolConnectionProxy, request: web.Request, is_public: bool
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'completed_update': CompletedUpdateOrganisation(),
                    'db_connected': DBConnector(connection),
                    'extracted_coc_number': ExtractedKvkId(),
                    'extracted_google_session_token': ExtractedGoogleSessionToken_(),
                    'extracted_organisation_fields': ExtractedOrganisationFields(
                        is_public=is_public
                    ),
                    'extracted_places_ids': ExtractedPlacesIds(),
                    'fetched_places_info': FetchedPlacesInfo(request=request),
                    'saved_place': SavedPlace(),
                    'saved_finance_place': SavedFinancePlace(),
                    'specific_coc_record': SpecificCocRecord(),
                    'updated': Updated_(),
                    'updated_organisation': UpdatedOrganisation(
                        request=request, is_public=is_public
                    ),
                }
            )
            .with_relations(
                {
                    'updated': {
                        'completed_update': [
                            {
                                'updated_organisation': [
                                    'extracted_organisation_fields',
                                    'db_connected',
                                    {
                                        'saved_place': [
                                            'db_connected',
                                            {
                                                'fetched_places_info': [
                                                    {
                                                        'specific_coc_record': [
                                                            'extracted_coc_number',
                                                            'db_connected',
                                                        ]
                                                    },
                                                    'extracted_places_ids',
                                                    'extracted_google_session_token',
                                                ]
                                                if is_public
                                                else [
                                                    'extracted_places_ids',
                                                    'extracted_google_session_token',
                                                ]
                                            },
                                        ]
                                    },
                                    {
                                        'saved_finance_place': [
                                            'db_connected',
                                            {
                                                'fetched_places_info': [
                                                    'extracted_places_ids',
                                                    'extracted_google_session_token',
                                                ]
                                            },
                                        ]
                                    },
                                ]
                            },
                        ]
                    }
                }
            )
        )
