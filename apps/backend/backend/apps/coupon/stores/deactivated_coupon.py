"""
backend.apps.coupon.stores.deactivated_coupon
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.coupon.extractors.protocols import ExtractedCouponIdProtocol
from backend.apps.coupon.models import CouponModel
from backend.apps.coupon.stores.protocols import CouponProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.reflow import Flowable
from backend.apps.database.stores import DBConnectedProtocol
from backend.utils import exceptions


class DeactivatedCoupon(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCouponIdProtocol -> (
        DeactivatedCoupon
    ) -> CouponProtocol
    """

    SQL_FILE_PATH: str = 'apps/coupon/queries/deactivated_coupon.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_coupon_id: ExtractedCouponIdProtocol

    async def output(self) -> CouponProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()
        error_payload = sql_values.pop('error_payload')

        try:
            deactivated_coupon = await self.run_query(
                'fetchrow_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'coupon_id': self._extracted_coupon_id.coupon_id,
                    error_payload['key']: error_payload['value'],
                },
            ) from exc
        else:
            return CouponProtocol(
                coupon=CouponModel(**deactivated_coupon)
                if deactivated_coupon
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        account_id = funcs.cast(account.account_id, 'int')
        coupon_id = funcs.cast(self._extracted_coupon_id.coupon_id, 'int')

        return {
            'error_payload': {
                'key': 'account_id',
                'value': account.account_id,
            },
            'account_id': account_id,
            'coupon_id': coupon_id,
        }
