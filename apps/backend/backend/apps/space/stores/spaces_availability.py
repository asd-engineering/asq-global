"""
backend.apps.space.resources.spaces_availability
"""

from typing import Any, Dict

from asyncpg import ForeignKeyViolationError
from buildpg import funcs, Values, MultipleValues

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.db_connected import DBConnectedProtocol
from backend.apps.space.extractors.protocols import (
    ExtractedSpacesAvailabilityFieldsProtocol,
)
from backend.apps.space.models import SpaceAvailability
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.apps.space.validators.protocols import PreparedSlotsProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class SpacesAvailability(Flowable, SQLReadingMixin):
    """
    PreparedSlotsProtocol |
    DBConnectedProtocol |
    ExtractedSpacesAvailabilityFieldsProtocol -> ( SpacesAvailability ) -> SpacesAvailabilityProtocol
    """

    SQL_FILE_PATH: str = 'apps/space/queries/add_spaces_availability.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_spaces_availability_fields: ExtractedSpacesAvailabilityFieldsProtocol
    _prepared_slots: PreparedSlotsProtocol

    async def output(self) -> SpacesAvailabilityProtocol:
        """
        Producing strongly typed output for other step-components
        """

        prepared_slots = self._prepared_slots.prepared_slots
        if not prepared_slots:
            return SpacesAvailabilityProtocol(spaces_availability=[])

        sql_values = self._prepare_sql_values()

        try:
            records = await self.run_query('fetch_b', **sql_values)
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_key='space.not_found',
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return SpacesAvailabilityProtocol(
                spaces_availability=[
                    SpaceAvailability(**slot) for slot in records
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        closing_reason = (
            self._extracted_spaces_availability_fields.availability_fields.reason
        )
        prepared_slots = self._prepared_slots.prepared_slots

        # filter duplicated slots
        filtered_slots = [
            dict(t)
            for t in {
                tuple(slot.model_dump().items()) for slot in prepared_slots
            }
        ]

        values = [
            Values(
                space_id=funcs.cast(item.get('space_id'), 'int'),
                slot_from=funcs.cast(item.get('slot_from'), 'timestamp'),
                slot_to=funcs.cast(item.get('slot_to'), 'timestamp'),
                is_opened=funcs.cast(item.get('is_opened'), 'boolean'),
                reason=funcs.cast(closing_reason, 'text'),
            )
            for item in filtered_slots
        ]
        multiple_values = MultipleValues(*values)

        space_availability_ids = (
            Values(*self._prepared_slots.space_availability_ids)
            if self._prepared_slots.space_availability_ids
            else Values(0)
        )

        return {
            'space_availability_ids': space_availability_ids,
            'timezone': funcs.cast(settings.DEFAULT_TIMEZONE, 'text'),
            'values': multiple_values,
        }
