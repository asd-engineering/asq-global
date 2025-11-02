"""
backend.apps.coupon.stores.added_coupon
"""

from typing import Any, Dict

from buildpg import funcs, Values

from backend.apps.coupon.extractors.protocols import (
    ExtractedCouponCreationFieldsProtocol,
)
from backend.apps.coupon.models import CouponModel
from backend.apps.coupon.stores.protocols import CouponProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.reflow import Flowable
from backend.apps.database.stores import DBConnectedProtocol
from backend.utils import exceptions


class AddedCoupon(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol |
    ExtractedVenueIdProtocol |
    ExtractedCouponCreationFieldsProtocol |
    CouponProtocol -> (
        AddedCoupon
    ) -> CouponProtocol
    """

    SQL_FILE_PATH: str = 'apps/coupon/queries/added_coupon.sql'

    # Inputs
    _coupon: CouponProtocol
    _db_connected: DBConnectedProtocol
    _extracted_coupon_fields: ExtractedCouponCreationFieldsProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> CouponProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            added_coupon = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'fields': self._extracted_coupon_fields.coupon_fields
                },
            ) from exc
        else:
            return CouponProtocol(
                coupon=CouponModel(**added_coupon) if added_coupon else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        values = Values(
            venue_id=funcs.cast(self._extracted_venue_id.venue_id, 'int'),
            space_id=funcs.cast(self._extracted_space_id.space_id, 'int'),
            coupon_code=funcs.cast(
                self._extracted_coupon_fields.coupon_fields.coupon_code,
                'varchar',
            ),
            coupon_description=funcs.cast(
                self._extracted_coupon_fields.coupon_fields.coupon_description,
                'varchar',
            ),
            starts_from=funcs.cast(
                self._extracted_coupon_fields.coupon_fields.starts_from,
                'timestamp',
            ),
            expires_at=funcs.cast(
                self._extracted_coupon_fields.coupon_fields.expires_at,
                'timestamp',
            ),
            discount_percentage=funcs.cast(
                self._extracted_coupon_fields.coupon_fields.discount_percentage,
                'smallint',
            ),
            usage_limit=funcs.cast(
                self._extracted_coupon_fields.coupon_fields.usage_limit,
                'smallint',
            ),
            is_active=funcs.cast(
                self._extracted_coupon_fields.coupon_fields.is_active,
                'boolean',
            ),
            is_multi_use=funcs.cast(
                self._extracted_coupon_fields.coupon_fields.is_multi_use,
                'boolean',
            ),
        )

        return {
            'values': values,
        }
