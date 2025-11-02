"""
backend.apps.organisation_reliability_rating.stores.updated_organisation_rating
"""

from typing import Optional, Union, Any, Dict

from aiohttp import web
from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.organisation_reliability_rating.models import (
    OrganisationRatingModel,
)
from backend.apps.organisation_reliability_rating.stores.protocols import (
    OrganisationRatingProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions
from backend.utils.graphql_request_context import GraphQLRequestContext


class UpdatedOrganisationRating(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    BookingProtocol -> (
        UpdatedOrganisationRating
    ) -> OrganisationRatingProtocol
    """

    SQL_FILE_PATH: str = 'apps/organisation_reliability_rating/queries/updated_organisation_reliability_rating.sql'

    # Inputs
    _booking: BookingProtocol
    _db_connected: DBConnectedProtocol

    # States
    _is_increased: bool

    def __init__(
        self,
        request: Optional[Union[web.Request, GraphQLRequestContext]] = None,
        is_increased: bool = False,
    ):
        """
        Instance init. Set if the service prices must include service fee or not.
        """

        super().__init__(request=request)
        self._is_increased = is_increased

    async def output(self) -> OrganisationRatingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            rating = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'booking_id': self._booking.booking.booking_id,
                },
            ) from exc
        else:
            return OrganisationRatingProtocol(
                rating=OrganisationRatingModel(**rating) if rating else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        booking = self._booking.booking
        account_id = funcs.cast(account.account_id, 'int')
        booking_id = funcs.cast(booking.booking_id, 'int')
        has_to_be_skipped = False
        is_increased = funcs.cast(self._is_increased, 'boolean')

        if self._booking.booking.origin_id:
            has_to_be_skipped = True

        return {
            'account_id': account_id,
            'booking_id': booking_id,
            'has_to_be_skipped': funcs.cast(has_to_be_skipped, 'boolean'),
            'is_increased': is_increased,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        account: AccountModel = self._request.get('account')
        booking = self._booking.booking

        if (
            not booking
            or not booking.booking_id
            or not account
            or not account.account_id
        ):
            raise exceptions.ConflictStateError(
                entity=self.__class__.__name__,
                error_text='Organisation rating can not be updated, booking or account is not provided',
            )
