"""
backend.apps.inventory.stores.space_service_balance
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.base.extractors.protocols import ExtractedPaginationProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingTimeslotsProtocol,
    ExtractedBookingEditModeProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.inventory.models import SpaceServiceBalanceModel
from backend.apps.inventory.stores.protocols import SpaceServiceBalanceProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class SpaceServiceBalance(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol |
    ExtractedBookingTimeslotsProtocol |
    ExtractedBookingEditModeProtocol |
    ExtractedPaginationProtocol -> (
        SpaceServiceBalance
    ) -> SpaceServiceBalanceProtocol
    """

    SQL_FILE_PATH = 'apps/inventory/queries/space_service_balance.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_edit_mode: ExtractedBookingEditModeProtocol
    _extracted_booking_timeslots: ExtractedBookingTimeslotsProtocol
    _extracted_pagination: ExtractedPaginationProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> SpaceServiceBalanceProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            records = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return SpaceServiceBalanceProtocol(
                space_service_balance_records=[
                    SpaceServiceBalanceModel(**balance) for balance in records
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_end = funcs.cast(
            self._extracted_booking_timeslots.booking_end, 'timestamp'
        )
        booking_id = funcs.cast(
            self._extracted_booking_edit_mode.booking_edit_mode.booking_id
            if self._extracted_booking_edit_mode.booking_edit_mode
            else None,
            'int',
        )
        booking_start = funcs.cast(
            self._extracted_booking_timeslots.booking_start, 'timestamp'
        )
        page = funcs.cast(self._extracted_pagination.pagination.page, 'int')
        size = funcs.cast(self._extracted_pagination.pagination.size, 'int')
        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'booking_end': booking_end,
            'booking_id': booking_id,
            'booking_start': booking_start,
            'page': page,
            'size': size,
            'space_id': space_id,
            'timezone': timezone,
        }
