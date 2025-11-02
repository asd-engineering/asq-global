"""
backend.apps.coupon.stores.all_coupons
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.account.types import UserRoleStates
from backend.apps.coupon.models import CouponModel
from backend.apps.coupon.stores.protocols import CouponsProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.reflow import Flowable
from backend.apps.database.stores import DBConnectedProtocol
from backend.utils import exceptions


class AllVenueCoupons(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueId -> (
        AllVenueCoupons
    ) -> CouponsProtocol
    """

    SQL_FILE_PATH: str = 'apps/coupon/queries/all_venue_coupons.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> CouponsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()
        error_payload = sql_values.pop('error_payload')

        try:
            coupons = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={error_payload['key']: error_payload['value']},
            ) from exc
        else:
            return CouponsProtocol(
                coupons=[CouponModel(**coupon) for coupon in coupons]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        organisation_id = funcs.cast(account.organisation_id, 'int')
        venue_id = funcs.cast(self._extracted_venue_id.venue_id, 'int')

        return {
            'error_payload': {
                'key': 'organisation_id',
                'value': account.organisation_id,
            },
            'organisation_id': organisation_id,
            'venue_id': venue_id,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        account: AccountModel = self._request.get('account')
        if (
            not account.account_state == UserRoleStates.VENDOR
            or not account.organisation_id
        ):
            raise exceptions.ApiAccessError(
                error_text='Only vendors can access this resource',
                entity=self.__class__.__name__,
                error_meta={'account': account.model_dump()},
            )
