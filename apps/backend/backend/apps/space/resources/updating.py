"""
backend.apps.space.resources.updating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.calendar.stores.unlinked_calendar import UnlinkedCalendar
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.organisation_reliability_rating.stores.specific_organisation_rating import (
    SpecificOrganisationRatingBySpaceId,
)
from backend.apps.space.extractors.extracted_space_id_ import ExtractedSpaceId_
from backend.apps.space.extractors.extracted_space_fields_ import (
    ExtractedSpaceFields_,
)
from backend.apps.space.signals.updated import Updated
from backend.apps.space.stores.updated_space import UpdatedSpace
from backend.apps.space.validators.completed_updated_space import (
    CompletedUpdatedSpace,
)
from backend.apps.space_category.extractors.extracted_space_categories_fields import (
    ExtractedSpaceCategoriesFields_,
)
from backend.apps.space_category.stores.updated_space_categories import (
    UpdatedSpaceCategories,
)
from backend.apps.space_category.validators.valid_space_categories_fields import (
    ValidSpaceCategoriesFields,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsSpaceOwner
from backend.utils.views import action


class Updating:
    """
    Mixin which adds an action to update the specific Space
    """

    @action(r'space/{space_id:\d+}/', 'PATCH', permissions=IsSpaceOwner)
    async def update_space(self, request: web.Request) -> web.Response:
        """
        Resource for updating the space with specified ID
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._space_updating_flow(
                connection, request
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
    def _space_updating_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'completed_updated_space': CompletedUpdatedSpace(),
                    'db_connected': DBConnector(connection),
                    'extracted_space_id': ExtractedSpaceId_(),
                    'extracted_space_categories_fields': ExtractedSpaceCategoriesFields_(),
                    'extracted_space_fields': ExtractedSpaceFields_(),
                    'specific_organisation_rating': SpecificOrganisationRatingBySpaceId(),
                    'unlinked_calendar': UnlinkedCalendar(request=request),
                    'updated': Updated(),
                    'updated_space': UpdatedSpace(request=request),
                    'updated_space_categories': UpdatedSpaceCategories(),
                    'valid_space_categories_fields': ValidSpaceCategoriesFields(),
                }
            )
            .with_relations(
                {
                    'updated': {
                        'completed_updated_space': {
                            'updated_space_categories': [
                                'db_connected',
                                'extracted_space_id',
                                {
                                    'valid_space_categories_fields': 'extracted_space_categories_fields',
                                },
                            ],
                            'updated_space': [
                                'db_connected',
                                'extracted_space_id',
                                'extracted_space_fields',
                                {
                                    # get organisation rating for the space
                                    'specific_organisation_rating': [
                                        'db_connected',
                                        'extracted_space_id',
                                    ],
                                },
                            ],
                            # optionally unlink external calendar when the space is deactivated
                            'unlinked_calendar': [
                                'db_connected',
                                'updated_space',
                            ],
                        }
                    }
                }
            )
        )
