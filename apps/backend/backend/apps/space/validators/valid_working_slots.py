"""
backend.apps.space.validators.valid_working_slots
"""

from datetime import timedelta
from typing import List, Dict, Any, Optional

from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import (
    ExtractedSpacesAvailabilityFieldsProtocol,
)
from backend.apps.space.models import PreparedSlotsModel
from backend.apps.space.validators.protocols import PreparedSlotsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ValidWorkingSlots(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpacesAvailabilityFieldsProtocol |
    PreparedSlotsProtocol -> (
        ValidWorkingSlots
    ) -> PreparedSlotsProtocol
    """

    SQL_FILE_PATH = 'apps/venue/queries/venue_working_time_by_space_id.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_fields: ExtractedSpacesAvailabilityFieldsProtocol
    _prepared_slots: PreparedSlotsProtocol

    async def output(self) -> PreparedSlotsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            working_days = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            prepared_slots = self._prepared_slots.prepared_slots

            working_days_mapping = {
                working_day['week_day']: {
                    'open_hours': working_day['open_time'] // 60,
                    'open_minutes': working_day['open_time'] % 60,
                    'close_hours': working_day['close_time'] // 60,
                    'close_minutes': working_day['close_time'] % 60,
                }
                for working_day in working_days
            }

            valid_working_time_slots = (
                await self._validate_slots_against_the_working_time(
                    prepared_slots,
                    working_days_mapping,
                    self._extracted_fields.availability_fields.is_month,
                )
            )

            return PreparedSlotsProtocol(
                prepared_slots=valid_working_time_slots,
                space_availability_ids=self._prepared_slots.space_availability_ids,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        try:
            space_id = self._prepared_slots.prepared_slots[0].space_id
        except (IndexError, AttributeError):
            space_id = None

        return {
            'space_id': funcs.cast(space_id, 'int'),
        }

    @staticmethod
    async def _validate_slots_against_the_working_time(
        slots: List[PreparedSlotsModel],
        working_days_mapping: Optional[Dict[int, Any]],
        is_month: bool,
    ) -> List[PreparedSlotsModel]:
        """
        The prepared slots are validated against the venue working time schedule.
        If the venue has a working time set by the vendor for the specific day and the slot start is
        less than the opening hours then the slot start is updated to the opening time point. The same
        works for the closing hours. If the slot end is greater than the closing hours - the slot end is
        updated to the closing time point.

        Example:

        Venue is opened on Mondays from 9-00 to 18-00.
        The vendor closes the venue from the availability page from 8-00 to 21-00.
        The selected time range will be updated according to the venue working time at this day.
        The starting slot will be moved forward to 9-00 and the closing slot will be moved back to 18-00.
        """

        valid_slots = []
        for slot in slots:
            slot.slot_to = slot.slot_to - timedelta(
                microseconds=1
            )  # workaround to have the day value not incremented

            # Get the list of all days within the selected by the user slot
            delta = slot.slot_to - slot.slot_from
            slot_days = [
                slot.slot_from + timedelta(days=i)
                for i in range(delta.days + 1)
            ]
            slot.slot_to = slot.slot_to + timedelta(
                microseconds=1
            )  # restore slot after workaround

            for day in slot_days:
                if (len(slot_days) == 1) and (not is_month):
                    # if the slot is within one day - use the user provided slot
                    valid_slots.append(slot)
                    continue

                day_number = day.isoweekday()  # Monday is 1, Sunday is 7

                try:
                    # build a datetime object representing the venue opening hours during the day provided
                    venue_opening_datetime = day.replace(
                        hour=working_days_mapping[day_number]['open_hours'],
                        minute=working_days_mapping[day_number][
                            'open_minutes'
                        ],
                    )

                    day_slot_start = venue_opening_datetime

                    if (
                        slot.slot_from > day_slot_start
                        and not is_month
                        and slot.slot_from.day == day.day
                    ):
                        # use the user provided slot start
                        day_slot_start = slot.slot_from

                    # build a datetime object representing the venue closing hours during the day provided
                    if working_days_mapping[day_number]['close_hours'] == 24:
                        # use next day and 00-00 time
                        venue_closing_datetime = day.replace(
                            hour=0,
                            minute=0,
                        )
                        venue_closing_datetime = (
                            venue_closing_datetime + timedelta(days=1)
                        )
                    else:
                        venue_closing_datetime = day.replace(
                            hour=working_days_mapping[day_number][
                                'close_hours'
                            ],
                            minute=working_days_mapping[day_number][
                                'close_minutes'
                            ],
                        )

                    day_slot_end = venue_closing_datetime

                    if (
                        slot.slot_to < day_slot_end
                        and not is_month
                        and slot.slot_to.day == day.day
                    ):
                        # use the user provided slot end
                        day_slot_end = slot.slot_to

                    valid_slots.append(
                        PreparedSlotsModel(
                            space_id=slot.space_id,
                            is_opened=slot.is_opened,
                            slot_from=day_slot_start,
                            slot_to=day_slot_end,
                        )
                    )
                except KeyError:
                    if is_month:
                        # skip if the venue has no working time for the day
                        continue
                    valid_slots.append(slot)
        return valid_slots
