"""
backend.apps.coupon.stores.edited_coupon
"""

from typing import Any, Dict

from buildpg import funcs, Values

from backend.apps.coupon.extractors.protocols import (
    ExtractedCouponIdProtocol,
    ExtractedCouponEditFieldsProtocol,
)
from backend.apps.coupon.models import CouponModel
from backend.apps.coupon.stores.protocols import CouponProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.reflow import Flowable
from backend.apps.database.stores import DBConnectedProtocol
from backend.utils import exceptions


class EditedCoupon(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCouponIdProtocol |
    ExtractedSpaceIdProtocol |
    ExtractedVenueIdProtocol |
    ExtractedCouponEditFieldsProtocol |
    CouponProtocol -> (
        EditedCoupon
    ) -> CouponProtocol
    """

    SQL_FILE_PATH: str = 'apps/coupon/queries/edited_coupon.sql'

    # Inputs
    _coupon: CouponProtocol
    _db_connected: DBConnectedProtocol
    _extracted_coupon_fields: ExtractedCouponEditFieldsProtocol
    _extracted_coupon_id: ExtractedCouponIdProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> CouponProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            edited_coupon = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'fields': self._extracted_coupon_fields.coupon_fields
                },
            ) from exc
        else:
            return CouponProtocol(
                coupon=CouponModel(**edited_coupon) if edited_coupon else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        coupon_id = funcs.cast(self._extracted_coupon_id.coupon_id, 'int')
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
            'coupon_id': coupon_id,
            'values': values,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if not any(
            [
                self._extracted_space_id.space_id,
                self._extracted_venue_id.venue_id,
            ]
        ):
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__,
                error_text='Space ID or Venue ID is not provided',
                error_type=exceptions.ErrorTypes.VALIDATION,
            )
