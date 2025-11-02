"""
backend.apps.space.signals.listed_spaces_availability
"""

import operator
from typing import List

from backend.apps.calendar.stores.protocols import CalendarEventsProtocol
from backend.apps.space.models import SpaceAvailability
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.reflow import Flowable
from backend.apps.base.protocols import GraphOutroProtocol


class ListedSpacesAvailability(Flowable):
    """
    SpacesAvailabilityProtocol |
    CalendarEventsProtocol -> (
        ListedSpacesAvailability
    ) -> GraphOutroProtocol
    """

    # Inputs
    _calendar_events: CalendarEventsProtocol
    _spaces_availability: SpacesAvailabilityProtocol

    def is_active(self) -> bool:
        """
        Define the component readiness.
        """

        return hasattr(self, '_spaces_availability')

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        spaces_availability_list = (
            self._spaces_availability.spaces_availability
        )

        opened_slots = list(
            filter(lambda x: x.is_opened, spaces_availability_list)
        )
        closed_slots = list(
            filter(lambda x: not x.is_opened, spaces_availability_list)
        )

        joined_opened_slots_list = self._join_adjacent_dates(opened_slots)
        joined_closed_slots_list = self._join_adjacent_dates(closed_slots)

        response = [
            space_availability.model_dump()
            for space_availability in joined_opened_slots_list
            + joined_closed_slots_list
        ]

        return GraphOutroProtocol(response=response, is_ready=True)

    @staticmethod
    def _join_adjacent_dates(
        slots_list: List[SpaceAvailability],
    ) -> List[SpaceAvailability]:
        """
        Helper method to collapse overlapping availability timestamps of the same space.

        Example:

        Space ID 1 has a set of opened and closed slots returned by the database query:
        - from 2020-01-01 10:00 to 2020-01-01 15:00 space is closed
        - from 2020-01-01 15:00 to 2020-01-01 17:00 space is closed
        - from 2020-01-01 17:00 to 2020-01-01 20:00 space is opened
        - from 2020-01-01 20:00 to 2020-01-01 22:00 space is opened

        The merged result will be:
        - from 2020-01-01 10:00 to 2020-01-01 17:00 space is closed
        - from 2020-01-01 17:00 to 2020-01-01 22:00 space is opened

        Collapsing operation is executed against each space individually.

        Slots that are not overlapping are not merged.
        Example:
        - from 2020-01-01 10:00 to 2020-01-01 15:00 space is closed
        - from 2020-01-01 16:00 to 2020-01-01 17:00 space is closed

        This won't be collapsed as there is no time overlap.
        """

        ranges_list = [
            [
                slot.space_availability_id,
                slot.slot_from,
                slot.slot_to,
                slot.space_id,
                slot.is_opened,
                slot.slot_name,
                slot.slot_description,
            ]
            for slot in slots_list
        ]
        collapsed_list = []
        if ranges_list:
            # sort first by space ID then by slot from timestamp
            sorted_ranges_list = sorted(
                ranges_list, key=operator.itemgetter(3, 2)
            )
            collapsed_list.append(sorted_ranges_list[0])

            for current in sorted_ranges_list:
                previous = collapsed_list[-1]
                if current[1] <= previous[2] and current[3] == previous[3]:
                    # if current timestamp overlaps the previous one for the same space - they are merged
                    previous[2] = max(previous[2], current[2])
                elif current not in collapsed_list:
                    # append the slot to the result list without changes
                    collapsed_list.append(current)

        return [
            SpaceAvailability(
                is_opened=slot[4],
                space_id=slot[3],
                slot_from=slot[1],
                slot_to=slot[2],
                slot_name=slot[5],
                slot_description=slot[6],
                space_availability_id=slot[0],
            )
            for slot in collapsed_list
        ]
