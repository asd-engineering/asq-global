"""
backend.apps.coupon.stores.applied_coupon
"""

from typing import Any, Dict, Optional

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.coupon.models import CouponModel
from backend.apps.coupon.stores.protocols import CouponProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.reflow import Flowable
from backend.apps.database.stores import DBConnectedProtocol
from backend.utils import exceptions


class AppliedCoupon(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    CouponProtocol -> (
        AppliedCoupon
    ) -> CouponProtocol
    """

    SQL_FILE_PATH: str = 'apps/coupon/queries/applied_coupon.sql'

    # Inputs
    _coupon: CouponProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> CouponProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()
        error_payload = sql_values.pop('error_payload')

        try:
            applied_coupon = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'coupon_id': self._coupon.coupon.coupon_id,
                    error_payload['key']: error_payload['value'],
                },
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

        account: Optional[AccountModel] = self._request.get('account')
        account_id = funcs.cast(account.account_id if account else None, 'int')
        coupon_id = funcs.cast(self._coupon.coupon.coupon_id, 'int')

        return {
            'error_payload': {
                'key': 'account_id',
                'value': account.account_id,
            },
            'account_id': account_id,
            'coupon_id': coupon_id,
        }
