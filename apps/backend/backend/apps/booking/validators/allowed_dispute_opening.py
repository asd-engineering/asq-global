"""
backend.apps.booking.validators.allowed_dispute_opening
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.booking.validators.protocols import (
    AllowedDisputeOpeningProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllowedDisputeOpening(Flowable, SQLReadingMixin):
    """
    ExtractedBookingIdProtocol |
    DBConnectedProtocol -> (
        AllowedDisputeOpening
    ) -> AllowedDisputeOpeningProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/allowed_dispute_opening.sql'

    # Inputs
    _extracted_booking_id: ExtractedBookingIdProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> AllowedDisputeOpeningProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            record = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            denial_reasons = []  # reasons for dispute opening denial
            # dispute can be opened only for passed bookings
            has_valid_status = record.get('has_valid_status')
            if not has_valid_status:
                denial_reasons.append(
                    f"Booking with ID {self._extracted_booking_id.booking_id} is not passed yet"
                )

            # dispute can be opened only within the order_dispute_th deadline
            is_deadline_valid = record.get('is_deadline_valid')
            if not is_deadline_valid:
                denial_reasons.append(
                    'Deadline for dispute opening has already passed'
                )

            is_allowed = all([has_valid_status, is_deadline_valid])

            return AllowedDisputeOpeningProtocol(
                is_dispute_allowed=is_allowed, denial_reasons=denial_reasons
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_id = funcs.cast(self._extracted_booking_id.booking_id, 'int')

        return {
            'booking_id': booking_id,
        }
