"""
backend.apps.space.validators.prepared_slots
"""


import contextlib
import datetime
from typing import List, Dict, Any

from asyncpg import Record
from buildpg import funcs, Values

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import (
    ExtractedSpacesAvailabilityFieldsProtocol,
)
from backend.apps.space.models import PreparedSlotsModel
from backend.apps.space.validators.protocols import PreparedSlotsProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class PreparedSlots(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpacesAvailabilityFieldsProtocol -> (
        PreparedSlots
    ) -> PreparedSlotsProtocol
    """

    SQL_FILE_PATH = 'apps/space/queries/intersected_slots.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_fields: ExtractedSpacesAvailabilityFieldsProtocol

    async def output(self) -> PreparedSlotsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._extracted_fields.availability_fields.spaces_ids:
            return PreparedSlotsProtocol(
                prepared_slots=[], space_availability_ids=[]
            )

        sql_values = self._prepare_sql_values()

        try:
            intersected_slots = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            space_availability_ids = [
                item.get('space_availability_id') for item in intersected_slots
            ]

            # Could be duplicates except availability_id
            prepared_slots = await self.prepare_updating_slots(
                intersected_slots,
                self._extracted_fields.availability_fields.slot_from,
                self._extracted_fields.availability_fields.slot_to,
                self._extracted_fields.availability_fields.is_opened,
                self._extracted_fields.availability_fields.spaces_ids,
            )

            return PreparedSlotsProtocol(
                prepared_slots=[
                    PreparedSlotsModel(**slot) for slot in prepared_slots
                ],
                space_availability_ids=space_availability_ids,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_ids_values = Values(
            *self._extracted_fields.availability_fields.spaces_ids
        )
        slot_from = funcs.cast(
            self._extracted_fields.availability_fields.slot_from, 'timestamp'
        )
        slot_to = funcs.cast(
            self._extracted_fields.availability_fields.slot_to, 'timestamp'
        )
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'slot_from': slot_from,
            'slot_to': slot_to,
            'space_ids': space_ids_values,
            'timezone': timezone,
        }

    async def prepare_updating_slots(
        self,
        intersected_slots: List[Record],
        new_slot_from: datetime,
        new_slot_to: datetime,
        new_is_opened: bool,
        spaces_ids: List[int],
    ) -> List[Dict[str, Any]]:
        """
        There are 4 cases how to update previously created slot.
        Prepare data for updating.
        """

        prepared_result_slots = []

        for slot in intersected_slots:
            space_id = slot.get('space_id')

            with contextlib.suppress(ValueError):
                spaces_ids.remove(space_id)

            old_slot_from = slot.get('slot_from')
            old_slot_to = slot.get('slot_to')
            old_is_opened = slot.get('is_opened')

            # Compare as UTC
            # TODO: Commented on Dec 8, 2023 after sudden bug, remove later if still works fine without it
            # can't subtract offset-naive and offset-aware datetime
            # old_utc_slot_from = old_slot_from.replace(
            #     tzinfo=datetime.timezone.utc
            # )
            # old_utc_slot_to = old_slot_to.replace(tzinfo=datetime.timezone.utc)
            # new_utc_slot_from = new_slot_from.replace(
            #     tzinfo=datetime.timezone.utc
            # )
            # new_utc_slot_to = new_slot_to.replace(tzinfo=datetime.timezone.utc)

            # Updating already created slot
            #  1 case:  old_from-----new_from-----new_to----old_to
            if new_slot_from > old_slot_from and new_slot_to < old_slot_to:
                slots = [
                    {
                        'slot_from': old_slot_from,
                        'slot_to': new_slot_from,
                        'is_opened': old_is_opened,
                    },
                    {
                        'slot_from': new_slot_from,
                        'slot_to': new_slot_to,
                        'is_opened': new_is_opened,
                    },
                    {
                        'slot_from': new_slot_to,
                        'slot_to': old_slot_to,
                        'is_opened': old_is_opened,
                    },
                ]
                prepared_result_slots = self.collect_slot_data(
                    prepared_result_slots,
                    space_id,
                    slots,
                )

            #  2 case: new_from-----old_from-----new_to----old_to
            elif new_slot_from <= old_slot_from and new_slot_to < old_slot_to:
                slots = [
                    {
                        'slot_from': new_slot_from,
                        'slot_to': new_slot_to,
                        'is_opened': new_is_opened,
                    },
                    {
                        'slot_from': new_slot_to,
                        'slot_to': old_slot_to,
                        'is_opened': old_is_opened,
                    },
                ]
                prepared_result_slots = self.collect_slot_data(
                    prepared_result_slots,
                    space_id,
                    slots,
                )

            #  3 case: old_from-----new_from-----old_to----new_to
            elif old_slot_from < new_slot_from and old_slot_to <= new_slot_to:
                slots = [
                    {
                        'slot_from': old_slot_from,
                        'slot_to': new_slot_from,
                        'is_opened': old_is_opened,
                    },
                    {
                        'slot_from': new_slot_from,
                        'slot_to': new_slot_to,
                        'is_opened': new_is_opened,
                    },
                ]
                prepared_result_slots = self.collect_slot_data(
                    prepared_result_slots,
                    space_id,
                    slots,
                )

            #  4 case: new_from-----old_from-----old_to----new_to
            elif new_slot_from <= old_slot_from and old_slot_to <= new_slot_to:
                slots = [
                    {
                        'slot_from': new_slot_from,
                        'slot_to': new_slot_to,
                        'is_opened': new_is_opened,
                    }
                ]
                prepared_result_slots = self.collect_slot_data(
                    prepared_result_slots,
                    space_id,
                    slots,
                )

        # There is no slot for this time. Just creating new slot
        for space_id in spaces_ids:
            slots = [
                {
                    'slot_from': new_slot_from,
                    'slot_to': new_slot_to,
                    'is_opened': new_is_opened,
                }
            ]

            prepared_result_slots = self.collect_slot_data(
                prepared_result_slots,
                space_id,
                slots,
            )

        return prepared_result_slots

    @staticmethod
    def collect_slot_data(
        prepared_result_slots: List[Dict[str, Any]],
        space_id: int,
        slots: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Collect all necessary data in collection for creating new slot
        """

        prepared_slots = [
            {
                'space_id': space_id,
                'is_opened': slot.get('is_opened'),
                'slot_from': slot.get('slot_from'),
                'slot_to': slot.get('slot_to'),
            }
            for slot in slots
        ]

        prepared_result_slots.extend(prepared_slots)
        return prepared_result_slots
