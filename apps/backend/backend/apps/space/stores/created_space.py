"""
backend.apps.space.stores.created_space
"""

from typing import Any, Dict

from asyncpg.exceptions import ForeignKeyViolationError
from asyncpg.exceptions import NotNullViolationError
from buildpg import funcs, Values

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import (
    ExtractedSpaceFieldsProtocol,
)
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedSpace(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceFieldsProtocol |
    ExtractedVenueIdProtocol | -> ( CreatedSpace ) -> SpaceProtocol
    """

    SQL_FILE_PATH: str = 'apps/space/queries/created_space.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol
    _space_fields: ExtractedSpaceFieldsProtocol

    async def output(self) -> SpaceProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            space = await self.run_query('fetchrow_b', **sql_values)
        except (ForeignKeyViolationError, NotNullViolationError) as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={'venue_id': self._extracted_venue_id.venue_id},
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'fields': self._space_fields.space_fields},
            ) from exc
        else:
            return SpaceProtocol(space=SpaceModel(**space) if space else None)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        fields = self._space_fields.space_fields
        values = Values(
            venue_id=funcs.cast(self._extracted_venue_id.venue_id, 'int'),
            internal_name=funcs.cast(fields.internal_name, 'varchar'),
            space_description=funcs.cast(fields.space_description, 'varchar'),
            access_instructions=funcs.cast(
                fields.access_instructions, 'varchar'
            ),
            booking_limit=funcs.cast(fields.booking_limit, 'int'),
            space_size=funcs.cast(fields.space_size, 'int'),
            has_discount=funcs.cast(fields.has_discount, 'boolean'),
            discount_percentage=funcs.cast(fields.discount_percentage, 'int'),
            discount_description=funcs.cast(
                fields.discount_description, 'varchar'
            ),
            wifi_name=funcs.cast(fields.wifi_name, 'varchar'),
            wifi_code=funcs.cast(fields.wifi_code, 'varchar'),
            space_booking_type=funcs.cast(
                fields.space_booking_type,
                'spacebookingtypes',
            ),
            cancellation_th=funcs.cast(fields.cancellation_th, 'int'),
            book_before_min_th=funcs.cast(fields.book_before_min_th, 'int'),
            book_before_max_th=funcs.cast(settings.BOOK_BEFORE_MAX_TH, 'int'),
            host_approval_th=funcs.cast(fields.host_approval_th, 'int'),
            short_day_price=funcs.cast(fields.short_day_price, 'float'),
            half_day_price=funcs.cast(fields.half_day_price, 'float'),
            day_price=funcs.cast(fields.day_price, 'float'),
            full_day_price=funcs.cast(fields.full_day_price, 'float'),
            service_break=funcs.cast(fields.service_break, 'int'),
            preparation_time=funcs.cast(fields.preparation_time, 'int'),
            is_afterpay_allowed=funcs.cast(fields.is_afterpay_allowed, 'bool'),
            is_payment_options_selectable=funcs.cast(
                fields.is_payment_options_selectable, 'bool'
            ),
        )

        return {
            'values': values,
        }
