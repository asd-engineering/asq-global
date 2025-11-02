"""
backend.apps.organisation.creating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.account_id_ import AccountId_
from backend.apps.account_organisation.stores.created_account_organisation_role import (
    CreatedAccountOrganisationRole,
)
from backend.apps.account_organisation.validators.unique_ownership import (
    UniqueOwnership,
)
from backend.apps.analytics.stores.analytics_webhook import AnalyticsWebhook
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
from backend.apps.organisation.signals.created import Created
from backend.apps.organisation.validators.valid_organisation import (
    ValidOrganisation,
)
from backend.apps.geo.extractors.extracted_places_ids import ExtractedPlacesIds
from backend.apps.geo.stores.fetched_places_info import FetchedPlacesInfo
from backend.apps.geo.stores.saved_place import SavedPlace
from backend.apps.geo.stores.saved_finance_place import SavedFinancePlace
from backend.apps.organisation.stores.created_organisation import (
    CreatedOrganisation,
)
from backend.apps.organisation.extractors.extracted_organisation_fields import (
    ExtractedOrganisationFields,
)
from backend.apps.organisation_reliability_rating.stores.created_organisation_reliability_rating import (
    CreatedOrganisationReliabilityRating,
)
from backend.apps.role.stores.owner_role import OwnerRole
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.views import action


class Creating:
    """
    Mixin which adds an action to create a new organisation
    """

    @action('organisation/private/', 'POST', permissions=IsAuthenticated)
    async def create_private_organisation(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for a new private organisation adding
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._organisation_creation_flow(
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

    @action('organisation/public/', 'POST', permissions=IsAuthenticated)
    async def create_public_organisation(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for a new public organisation adding
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._organisation_creation_flow(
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
    def _organisation_creation_flow(
        connection: PoolConnectionProxy,
        request: web.Request,
        is_public: bool,
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'analytics_webhook': AnalyticsWebhook(request=request),
                    'created': Created(),
                    'created_account_organisation_role': CreatedAccountOrganisationRole(),
                    'created_organisation': CreatedOrganisation(
                        is_public=is_public
                    ),
                    'created_organisation_reliability_rating': CreatedOrganisationReliabilityRating(),
                    'db_connected': DBConnector(connection),
                    'extracted_account_id': AccountId_(),
                    'extracted_coc_number': ExtractedKvkId(),
                    'extracted_google_session_token': ExtractedGoogleSessionToken_(),
                    'extracted_organisation_fields': ExtractedOrganisationFields(
                        is_public=is_public
                    ),
                    'extracted_places_ids': ExtractedPlacesIds(),
                    'fetched_places_info': FetchedPlacesInfo(request=request),
                    'owner_role': OwnerRole(),
                    'saved_place': SavedPlace(),
                    'saved_finance_place': SavedFinancePlace(),
                    'specific_coc_record': SpecificCocRecord(),
                    'unique_ownership': UniqueOwnership(),
                    'valid_organisation': ValidOrganisation(),
                }
            )
            .with_relations(
                {
                    'created': {
                        # create organisation
                        'created_organisation': [
                            'extracted_account_id',
                            'extracted_organisation_fields',
                            'db_connected',
                            {
                                # check the organisation is not duplicated
                                'valid_organisation': [
                                    'db_connected',
                                    'extracted_organisation_fields',
                                ],
                            },
                            {
                                # check the user has no other organisations created
                                'unique_ownership': [
                                    'db_connected',
                                    'extracted_account_id',
                                    {'owner_role': 'db_connected'},
                                ]
                            },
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
                        ],
                        # create account-organisation-role relation
                        'created_account_organisation_role': [
                            'db_connected',
                            'extracted_account_id',
                            {'owner_role': 'db_connected'},
                            'created_organisation',
                        ],
                        # push organisation details to the analytics webhook
                        'analytics_webhook': 'created_organisation',
                        # create organisation reliability rating
                        'created_organisation_reliability_rating': [
                            'db_connected',
                            'created_organisation',
                        ],
                    },
                }
            )
        )
