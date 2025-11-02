"""
backend.apps.coupon.stores.specific_coupon
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.coupon.extractors.protocols import ExtractedCouponIdProtocol
from backend.apps.coupon.models import CouponModel
from backend.apps.coupon.stores.protocols import CouponProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.reflow import Flowable
from backend.apps.database.stores import DBConnectedProtocol
from backend.utils import exceptions


class LatestActiveUserCoupon(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol -> (
        LatestActiveUserCoupon
    ) -> CouponProtocol
    """

    SQL_FILE_PATH: str = 'apps/coupon/queries/latest_active_user_coupon.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> CouponProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account: AccountModel = self._request.get('account')
        account_id = account.account_id if account else None

        if not all([account_id, self._extracted_space_id.space_id]):
            return CouponProtocol(coupon=None)

        sql_values = self._prepare_sql_values(account_id=account_id)

        try:
            applied_coupon = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'account_id': account_id},
            ) from exc
        else:
            return CouponProtocol(
                coupon=CouponModel(**applied_coupon)
                if applied_coupon
                else None
            )

    def _prepare_sql_values(self, account_id: int) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(account_id, 'int')
        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')

        return {
            'account_id': account_id,
            'space_id': space_id,
        }


class SpecificCoupon(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCouponIdProtocol -> (
        SpecificCoupon
    ) -> CouponProtocol
    """

    SQL_FILE_PATH: str = 'apps/coupon/queries/specific_coupon.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_coupon_id: ExtractedCouponIdProtocol

    async def output(self) -> CouponProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._extracted_coupon_id.coupon_id:
            return CouponProtocol(coupon=None)

        sql_values = self._prepare_sql_values()

        try:
            applied_coupon = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'coupon_id': self._extracted_coupon_id.coupon_id},
            ) from exc
        else:
            return CouponProtocol(
                coupon=CouponModel(**applied_coupon)
                if applied_coupon
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        coupon_id = funcs.cast(self._extracted_coupon_id.coupon_id, 'int')

        return {
            'coupon_id': coupon_id,
        }
