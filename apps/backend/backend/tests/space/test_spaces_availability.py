"""
backend.tests.test_spaces_availability
"""

import random
from datetime import datetime, timedelta
from enum import Enum, auto

import pytest
import pytz

from backend.apps.space.extractors.protocols import (
    ExtractedSpacesAvailabilityFieldsProtocol,
)
from backend.apps.space.models import PreparedSlotsModel
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.apps.space.stores.spaces_availability import SpacesAvailability
from backend.apps.space.validators.models import SpacesAvailabilityInputModel
from backend.apps.space.validators.prepared_slots import PreparedSlots
from backend.apps.space.validators.protocols import PreparedSlotsProtocol
from backend.apps.space.validators.valid_working_slots import ValidWorkingSlots
from backend.main import settings
from backend.tests.conftest import truncate_table


class PreparedSlotsTestCase(Enum):
    """
    Test cases for the PreparedSlots validator.

    Examples below are described as a graph. The legend for a graph is:
    [ = new start slot
    ] = new end slot
    ES = existing start slot
    EE = existing end slot

    Description:
    1) NO_PREVIOUS_AVAILABILITY_RECORDS_OPEN
    When the space(s) is opened and there are no other records in the `space_availability` table
    that relate to the provided space(s). In other words, there is no previous space availability history.

    2) NO_PREVIOUS_AVAILABILITY_RECORDS_CLOSE
    The same as above but for closing the space(s).

    3) NEW_SLOTS_INSIDE_OLD_SLOTS_OPEN
    When space(s) is opened and there is an existing record in the `space_availability` table. In other words,
    when the user manages the space(s) which is already opened or closed for the dates which are fully overlapping
    with the provided new slots.

    Graph:
                        ES             [               ]                 EE
                      10:00         11:00             15:00             16:00

    4) NEW_SLOTS_INSIDE_OLD_SLOTS_CLOSE
    The same as above but for closing the space(s).

    5) NEW_SLOTS_LEFT_OFFSET_OPEN
    When space(s) is opened and there is an existing record in the `space_availability` table. In other words,
    when the user manages the space(s) which is already opened or closed for the dates which are overlapping
    with the provided new slots only by the right border.

    Graph:
                        [             ES               ]                 EE
                      10:00         11:00             15:00             16:00

    6) NEW_SLOTS_LEFT_OFFSET_CLOSE
    The same as above but for closing the space(s).

    7) NEW_SLOTS_RIGHT_OFFSET_OPEN
    When space(s) is opened and there is an existing record in the `space_availability` table. In other words,
    when the user manages the space(s) which is already opened or closed for the dates which are overlapping
    with the provided new slots only by the left border.

    Graph:
                        ES            [                 EE                ]
                      10:00         11:00             15:00             16:00

    8) NEW_SLOTS_RIGHT_OFFSET_CLOSE
    The same as above but for closing the space(s).

    9) OLD_SLOTS_INSIDE_NEW_SLOTS_OPEN
    When space(s) is opened and there is an existing record in the `space_availability` table. In other words,
    when the user manages the space(s) which is already opened or closed for the dates which are fully overlapping
    with the provided new slots.

    Graph:
                        [             ES                EE                ]
                      10:00         11:00             15:00             16:00

    10) OLD_SLOTS_INSIDE_NEW_SLOTS_CLOSE
    The same as above but for closing the space(s).
    """

    NO_PREVIOUS_AVAILABILITY_RECORDS_OPEN = auto()
    NO_PREVIOUS_AVAILABILITY_RECORDS_CLOSE = auto()
    NEW_SLOTS_INSIDE_OLD_SLOTS_OPEN = auto()
    NEW_SLOTS_INSIDE_OLD_SLOTS_CLOSE = auto()
    NEW_SLOTS_LEFT_OFFSET_OPEN = auto()
    NEW_SLOTS_LEFT_OFFSET_CLOSE = auto()
    NEW_SLOTS_RIGHT_OFFSET_OPEN = auto()
    NEW_SLOTS_RIGHT_OFFSET_CLOSE = auto()
    OLD_SLOTS_INSIDE_NEW_SLOTS_OPEN = auto()
    OLD_SLOTS_INSIDE_NEW_SLOTS_CLOSE = auto()


@pytest.mark.asyncio
class TestPreparedSlots:
    @staticmethod
    async def _get_extracted_space_availability_protocol(
        space_ids, slot_start, slot_end, is_opened
    ):
        fields = {
            'spaces_ids': space_ids,
            'slot_from': slot_start,
            'slot_to': slot_end,
            'is_opened': is_opened,
        }
        return ExtractedSpacesAvailabilityFieldsProtocol(
            availability_fields=SpacesAvailabilityInputModel(**fields)
        )

    @staticmethod
    async def _get_spaces(conn):
        spaces = await conn.fetch(
            """
            select	s.space_id, sa.space_id as has_availability_record
            from	"space" s
            left join space_availability sa on s.space_id = sa.space_id
            where	s.venue_id = (
                        select 	v.venue_id
                        from	venue v
                        join	"space" s on s.venue_id = v.venue_id
                        group by v.venue_id
                        having 	count(s.space_id) > 2
                        limit   1
                    )
            order by random()
            limit   2;
            """
        )
        assert spaces
        return spaces

    @staticmethod
    async def _prepare_availability_table(conn, test_case, spaces):
        random_space_id = random.choice(
            [space['space_id'] for space in spaces]
        )

        # truncate the availability table
        await truncate_table(conn, 'space_availability', is_cascade=True)

        if test_case not in (
            PreparedSlotsTestCase.NO_PREVIOUS_AVAILABILITY_RECORDS_OPEN,
            PreparedSlotsTestCase.NO_PREVIOUS_AVAILABILITY_RECORDS_CLOSE,
        ):
            # add space availability record for one of the selected spaces
            added_availability = await conn.fetchrow(
                """
                insert into space_availability(space_id, slot_from, slot_to, is_opened)
                select  $1
                ,       now() + interval '1 day'
                ,       now() + interval '1 day 4 hours'
                ,       true
                returning space_availability.*;
                """,
                random_space_id,
            )
            assert added_availability

    @staticmethod
    async def _get_existing_slots(conn, space_ids):
        existing_slots = await conn.fetchrow(
            """
            select  sa.slot_from at time zone 'Europe/Amsterdam' as slot_from,
                    sa.slot_to at time zone 'Europe/Amsterdam' as slot_to,
                    sa.is_opened
            from    space_availability sa
            where   sa.space_id = any($1::int[])
            limit   1;
            """,
            space_ids,
        )
        return existing_slots

    @staticmethod
    def _prepare_slots(test_case, existing_slot_from, existing_slot_to):
        slot_start, slot_end = None, None

        if test_case in (
            PreparedSlotsTestCase.NEW_SLOTS_INSIDE_OLD_SLOTS_OPEN,
            PreparedSlotsTestCase.NEW_SLOTS_INSIDE_OLD_SLOTS_CLOSE,
        ):
            # update slots to be inside the existing one
            slot_start = existing_slot_from + timedelta(
                hours=1
            )  # 1 hour from the existing start
            slot_end = existing_slot_to - timedelta(
                hours=1
            )  # 1 hour before existing end
        elif test_case in (
            PreparedSlotsTestCase.NEW_SLOTS_LEFT_OFFSET_OPEN,
            PreparedSlotsTestCase.NEW_SLOTS_LEFT_OFFSET_CLOSE,
        ):
            # update slots to be with left offset with the existing slot
            slot_start = existing_slot_from - timedelta(
                hours=1
            )  # 1 hour before the existing start
            slot_end = existing_slot_to - timedelta(
                hours=1
            )  # 1 hour before existing end
        elif test_case in (
            PreparedSlotsTestCase.NEW_SLOTS_RIGHT_OFFSET_OPEN,
            PreparedSlotsTestCase.NEW_SLOTS_RIGHT_OFFSET_CLOSE,
        ):
            # update slots to be with right offset with the existing slot
            slot_start = existing_slot_from + timedelta(
                hours=1
            )  # 1 hour after the existing start
            slot_end = existing_slot_to + timedelta(
                hours=1
            )  # 1 hour after existing end
        elif test_case in (
            PreparedSlotsTestCase.OLD_SLOTS_INSIDE_NEW_SLOTS_OPEN,
            PreparedSlotsTestCase.OLD_SLOTS_INSIDE_NEW_SLOTS_CLOSE,
        ):
            # update slots to be outside the existing one
            slot_start = existing_slot_from - timedelta(
                hours=1
            )  # 1 hour before the existing start
            slot_end = existing_slot_to + timedelta(
                hours=1
            )  # 1 hour after existing end
        return (
            slot_start,
            f'{slot_start:%Y-%m-%d %H:%M}',
            slot_end,
            f'{slot_end:%Y-%m-%d %H:%M}',
        )

    @staticmethod
    def _get_next_element(iterator_):
        next_slot = next(iterator_)
        result_start = next_slot.slot_from
        result_end = next_slot.slot_to
        result_is_opened = next_slot.is_opened
        return result_start, result_end, result_is_opened

    @pytest.mark.parametrize(
        'test_case,expected_slots_length',
        [
            (PreparedSlotsTestCase.NO_PREVIOUS_AVAILABILITY_RECORDS_OPEN, 2),
            (PreparedSlotsTestCase.NO_PREVIOUS_AVAILABILITY_RECORDS_CLOSE, 2),
            (PreparedSlotsTestCase.NEW_SLOTS_INSIDE_OLD_SLOTS_OPEN, 4),
            (PreparedSlotsTestCase.NEW_SLOTS_INSIDE_OLD_SLOTS_CLOSE, 4),
            (PreparedSlotsTestCase.NEW_SLOTS_LEFT_OFFSET_OPEN, 3),
            (PreparedSlotsTestCase.NEW_SLOTS_LEFT_OFFSET_CLOSE, 3),
            (PreparedSlotsTestCase.NEW_SLOTS_RIGHT_OFFSET_OPEN, 3),
            (PreparedSlotsTestCase.NEW_SLOTS_RIGHT_OFFSET_CLOSE, 3),
            (PreparedSlotsTestCase.OLD_SLOTS_INSIDE_NEW_SLOTS_OPEN, 2),
            (PreparedSlotsTestCase.OLD_SLOTS_INSIDE_NEW_SLOTS_CLOSE, 2),
        ],
    )
    async def test_prepared_slots(
        self, db_protocol_rollback, test_case, expected_slots_length
    ):
        conn = db_protocol_rollback.connection

        # test preparations
        is_opened = False
        if test_case in (
            PreparedSlotsTestCase.NO_PREVIOUS_AVAILABILITY_RECORDS_OPEN,
            PreparedSlotsTestCase.NEW_SLOTS_INSIDE_OLD_SLOTS_OPEN,
            PreparedSlotsTestCase.NEW_SLOTS_LEFT_OFFSET_OPEN,
            PreparedSlotsTestCase.NEW_SLOTS_RIGHT_OFFSET_OPEN,
            PreparedSlotsTestCase.OLD_SLOTS_INSIDE_NEW_SLOTS_OPEN,
        ):
            is_opened = True

        # get 2 space IDs to operate with within the test
        spaces = await self._get_spaces(conn)
        space_ids = [space['space_id'] for space in spaces]
        assert len(space_ids) == 2

        # prepare availability table for tests
        await self._prepare_availability_table(conn, test_case, spaces)

        # get existing availability record
        existing_slots = await self._get_existing_slots(conn, space_ids)
        existing_slot_from, existing_slot_to, existing_is_opened = (
            None,
            None,
            None,
        )

        if test_case not in (
            PreparedSlotsTestCase.NO_PREVIOUS_AVAILABILITY_RECORDS_OPEN,
            PreparedSlotsTestCase.NO_PREVIOUS_AVAILABILITY_RECORDS_CLOSE,
        ):
            assert existing_slots
            existing_slot_from = existing_slots['slot_from']
            assert existing_slot_from
            existing_slot_to = existing_slots['slot_to']
            assert existing_slot_to
            existing_is_opened = existing_slots['is_opened']
            assert existing_is_opened is not None

        # prepare the slots
        now = datetime.now()
        slot_start = now + timedelta(days=1)
        slot_start_normalized = slot_start.replace(hour=10, minute=0)  # 10:00
        slot_end = slot_start_normalized + timedelta(hours=8)  # 18:00
        slot_start_as_string = f'{slot_start_normalized:%Y-%m-%d %H:%M}'
        slot_end_as_string = f'{slot_end:%Y-%m-%d %H:%M}'

        if test_case not in (
            PreparedSlotsTestCase.NO_PREVIOUS_AVAILABILITY_RECORDS_OPEN,
            PreparedSlotsTestCase.NO_PREVIOUS_AVAILABILITY_RECORDS_CLOSE,
        ):
            (
                slot_start,
                slot_start_as_string,
                slot_end,
                slot_end_as_string,
            ) = self._prepare_slots(
                test_case, existing_slot_from, existing_slot_to
            )

        validator = PreparedSlots()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        extracted_space_availability_protocol = (
            await self._get_extracted_space_availability_protocol(
                space_ids, slot_start_as_string, slot_end_as_string, is_opened
            )
        )
        validator.input(extracted_space_availability_protocol)
        assert validator.is_active()
        result = await validator.output()
        assert isinstance(result, PreparedSlotsProtocol)
        assert len(result.prepared_slots) == expected_slots_length
        result_as_iterator = iter(result.prepared_slots)

        if test_case in (
            PreparedSlotsTestCase.NO_PREVIOUS_AVAILABILITY_RECORDS_OPEN,
            PreparedSlotsTestCase.NO_PREVIOUS_AVAILABILITY_RECORDS_CLOSE,
        ):
            assert len(result.prepared_slots) == 2
            result_space_ids = {
                slot.space_id for slot in result.prepared_slots
            }
            assert sorted(set(space_ids)) == sorted(set(result_space_ids))

            for _ in result.prepared_slots:
                (
                    result_start,
                    result_end,
                    result_is_opened,
                ) = self._get_next_element(result_as_iterator)
                assert result_start.hour == slot_start_normalized.hour
                assert result_end.hour == slot_end.hour
                assert result_is_opened == is_opened
        elif test_case in (
            PreparedSlotsTestCase.NEW_SLOTS_INSIDE_OLD_SLOTS_OPEN,
            PreparedSlotsTestCase.NEW_SLOTS_INSIDE_OLD_SLOTS_CLOSE,
        ):
            assert len(result.prepared_slots) == 4

            (
                result_start,
                result_end,
                result_is_opened,
            ) = self._get_next_element(result_as_iterator)
            assert result_start.hour == existing_slot_from.hour
            assert result_end.hour == slot_start.hour
            assert result_is_opened == existing_is_opened

            (
                result_start,
                result_end,
                result_is_opened,
            ) = self._get_next_element(result_as_iterator)
            assert result_start.hour == slot_start.hour
            assert result_end.hour == slot_end.hour
            assert result_is_opened == is_opened

            (
                result_start,
                result_end,
                result_is_opened,
            ) = self._get_next_element(result_as_iterator)
            assert result_start.hour == slot_end.hour
            assert result_end.hour == existing_slot_to.hour
            assert result_is_opened == existing_is_opened

            (
                result_start,
                result_end,
                result_is_opened,
            ) = self._get_next_element(result_as_iterator)
            assert result_start.hour == slot_start.hour
            assert result_end.hour == slot_end.hour
            assert result_is_opened == is_opened
        elif test_case in (
            PreparedSlotsTestCase.NEW_SLOTS_LEFT_OFFSET_OPEN,
            PreparedSlotsTestCase.NEW_SLOTS_LEFT_OFFSET_CLOSE,
        ):
            assert len(result.prepared_slots) == 3

            (
                result_start,
                result_end,
                result_is_opened,
            ) = self._get_next_element(result_as_iterator)
            assert result_start.hour == slot_start.hour
            assert result_end.hour == slot_end.hour
            assert result_is_opened == is_opened

            (
                result_start,
                result_end,
                result_is_opened,
            ) = self._get_next_element(result_as_iterator)
            assert result_start.hour == slot_end.hour
            assert result_end.hour == existing_slot_to.hour
            assert result_is_opened == existing_is_opened

            (
                result_start,
                result_end,
                result_is_opened,
            ) = self._get_next_element(result_as_iterator)
            assert result_start.hour == slot_start.hour
            assert result_end.hour == slot_end.hour
            assert result_is_opened == is_opened
        elif test_case in (
            PreparedSlotsTestCase.NEW_SLOTS_RIGHT_OFFSET_OPEN,
            PreparedSlotsTestCase.NEW_SLOTS_RIGHT_OFFSET_CLOSE,
        ):
            assert len(result.prepared_slots) == 3

            (
                result_start,
                result_end,
                result_is_opened,
            ) = self._get_next_element(result_as_iterator)
            assert result_start.hour == existing_slot_from.hour
            assert result_end.hour == slot_start.hour
            assert result_is_opened == existing_is_opened

            (
                result_start,
                result_end,
                result_is_opened,
            ) = self._get_next_element(result_as_iterator)
            assert result_start.hour == slot_start.hour
            assert result_end.hour == slot_end.hour
            assert result_is_opened == is_opened

            (
                result_start,
                result_end,
                result_is_opened,
            ) = self._get_next_element(result_as_iterator)
            assert result_start.hour == slot_start.hour
            assert result_end.hour == slot_end.hour
            assert result_is_opened == is_opened
        elif test_case in (
            PreparedSlotsTestCase.OLD_SLOTS_INSIDE_NEW_SLOTS_OPEN,
            PreparedSlotsTestCase.OLD_SLOTS_INSIDE_NEW_SLOTS_CLOSE,
        ):
            assert len(result.prepared_slots) == 2

            for _ in result.prepared_slots:
                (
                    result_start,
                    result_end,
                    result_is_opened,
                ) = self._get_next_element(result_as_iterator)
                assert result_start.hour == slot_start.hour
                assert result_end.hour == slot_end.hour
                assert result_is_opened == is_opened


@pytest.mark.asyncio
class TestSpacesAvailability:
    @staticmethod
    async def _get_prepared_slots_protocol(
        db_protocol_rollback, space_ids, slot_start, slot_end, is_opened
    ):
        validator = PreparedSlots()
        validator.input(db_protocol_rollback)
        fields = {
            'spaces_ids': space_ids,
            'slot_from': slot_start,
            'slot_to': slot_end,
            'is_opened': is_opened,
        }
        extracted_space_availability_protocol = (
            ExtractedSpacesAvailabilityFieldsProtocol(
                availability_fields=SpacesAvailabilityInputModel(**fields)
            )
        )
        validator.input(extracted_space_availability_protocol)
        return await validator.output()

    @pytest.mark.parametrize(
        'is_opened,has_description',
        [(True, False), (False, False), (False, True)],
    )
    async def test_spaces_availability(
        self, db_protocol_rollback, is_opened, has_description
    ):
        conn = db_protocol_rollback.connection

        # clean the availability table
        await truncate_table(conn, 'space_availability', is_cascade=True)

        # get space IDs to operate with
        spaces = await conn.fetch(
            """
            select	s.space_id
            from	"space" s
            where	s.venue_id = (
                        select 	v.venue_id
                        from	venue v
                        join	"space" s on s.venue_id = v.venue_id
                        group by v.venue_id
                        having 	count(s.space_id) > 2
                        limit   1
                    );
            """
        )
        assert spaces
        space_ids = [space['space_id'] for space in spaces]
        assert space_ids

        # prepare the slots
        now = datetime.now()
        slot_start = now + timedelta(days=1)
        slot_start_normalized = slot_start.replace(
            hour=10, minute=0, second=0, microsecond=0
        )  # 10:00
        slot_end = slot_start_normalized + timedelta(hours=8)  # 18:00
        slot_start_as_string = f'{slot_start_normalized:%Y-%m-%d %H:%M}'
        slot_end_as_string = f'{slot_end:%Y-%m-%d %H:%M}'

        store = SpacesAvailability()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        _fields = {
            'spaces_ids': space_ids,
            'slot_from': slot_start_as_string,
            'slot_to': slot_end_as_string,
            'is_opened': is_opened,
            'reason': 'test' if has_description else None,
        }

        extracted_spaces_availability_fields_protocol = (
            ExtractedSpacesAvailabilityFieldsProtocol(
                availability_fields=SpacesAvailabilityInputModel(**_fields)
            )
        )
        store.input(extracted_spaces_availability_fields_protocol)
        assert not store.is_active()

        prepared_slots_protocol = await self._get_prepared_slots_protocol(
            db_protocol_rollback,
            space_ids,
            slot_start_as_string,
            slot_end_as_string,
            is_opened,
        )
        store.input(prepared_slots_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpacesAvailabilityProtocol)
        assert result.spaces_availability

        # check the returned records contain the same space IDs the request had
        assert sorted(space_ids) == sorted(
            space.space_id for space in result.spaces_availability
        )

        # check the slots are the same the request had (with venue timezone awareness)
        slots = {
            (space.slot_from, space.slot_to, space.is_opened)
            for space in result.spaces_availability
        }
        assert slots
        assert len(slots) == 1

        result_start, result_end, result_is_opened = next(iter(slots))
        assert result_start
        assert result_end
        assert result_is_opened == is_opened

        # convert result slots from timestamp to datetime objects
        result_start_as_dt = datetime.fromtimestamp(
            result_start, tz=pytz.timezone(settings.DEFAULT_TIMEZONE)
        )
        result_end_as_dt = datetime.fromtimestamp(
            result_end, tz=pytz.timezone(settings.DEFAULT_TIMEZONE)
        )

        # check the result slots are the same the request had
        assert slot_start_as_string == f'{result_start_as_dt:%Y-%m-%d %H:%M}'
        assert slot_end_as_string == f'{result_end_as_dt:%Y-%m-%d %H:%M}'

        for slot in result.spaces_availability:
            # check the trigger for calendar_event_uid field is working
            assert int(slot.space_availability_id) == int(
                slot.calendar_event_uid
            )
            assert slot.slot_name is None
            assert bool(slot.slot_description) == has_description


@pytest.mark.asyncio
class TestValidWorkingSlots:
    @staticmethod
    def _get_extracted_spaces_availability_fields_protocol(
        test_case, space_ids, is_month, is_opened
    ):
        fields = {'spaces_ids': space_ids}

        now = datetime.now()
        month = now.month

        if test_case in (
            'one_day_closed_for_one_space_month_view',
            'one_day_closed_for_two_spaces_month_view',
            'weekend_closed_for_one_space_month_view',
        ):
            slot_from = now.replace(
                month=month + 1 if month < 12 else 1, day=15, hour=0, minute=0
            )
            slot_to = slot_from + timedelta(days=1)
        elif test_case in ('week_closed_for_one_space_month_view',):
            slot_from = now.replace(
                month=month + 1 if month < 12 else 1, day=15, hour=0, minute=0
            )
            slot_to = slot_from + timedelta(days=8)
        else:
            slot_from = now.replace(
                month=month + 1 if month < 12 else 1, day=15, hour=10, minute=0
            )
            slot_to = slot_from + timedelta(hours=2)

        fields['slot_from'] = f'{slot_from:%Y-%m-%d %H:%M}'
        fields['slot_to'] = f'{slot_to:%Y-%m-%d %H:%M}'
        fields['is_month'] = is_month
        fields['is_opened'] = is_opened
        return ExtractedSpacesAvailabilityFieldsProtocol(
            availability_fields=SpacesAvailabilityInputModel(**fields)
        )

    @staticmethod
    def _get_prepared_slots_protocol(
        extracted_spaces_availability_fields_protocol,
    ):
        availability_ids = []  # not needed to test the logic
        prepared_slots = [
            PreparedSlotsModel(
                space_id=space_id,
                is_opened=extracted_spaces_availability_fields_protocol.availability_fields.is_opened,
                slot_from=extracted_spaces_availability_fields_protocol.availability_fields.slot_from,
                slot_to=extracted_spaces_availability_fields_protocol.availability_fields.slot_to,
            )
            for space_id in extracted_spaces_availability_fields_protocol.availability_fields.spaces_ids
        ]

        return PreparedSlotsProtocol(
            prepared_slots=prepared_slots,
            space_availability_ids=availability_ids,
        )

    @staticmethod
    async def _get_space_ids(conn, test_case):
        spaces = await conn.fetch(
            """
            select	s.space_id
            from	"space" s
            join	venue v on v.venue_id = s.venue_id
            where	v.venue_id = (
                        select  v.venue_id
                        from    venue v
                        join    "space" s on s.venue_id  = v.venue_id
                        group by v.venue_id
                        having  count(s.space_id) > 2
                        order by random()
                        limit	1
                    );
            """
        )
        assert spaces

        test_case_space_number_map = {
            'one_day_closed_for_one_space_month_view': 1,
            'one_day_closed_for_two_spaces_month_view': 2,
            'one_day_closed_for_one_space_week_view': 1,
            'one_day_closed_for_two_spaces_week_view': 2,
            'weekend_closed_for_one_space_month_view': 1,
        }

        space_ids = [
            space.get('space_id')
            for space in spaces[: test_case_space_number_map.get(test_case, 1)]
        ]
        assert space_ids
        return space_ids

    @staticmethod
    def _get_is_month(test_case):
        is_month_map = {
            'one_day_closed_for_one_space_month_view': True,
            'one_day_closed_for_two_spaces_month_view': True,
            'weekend_closed_for_one_space_month_view': True,
            'week_closed_for_one_space_month_view': True,
        }
        return is_month_map.get(test_case, False)

    @staticmethod
    def _get_is_opened(test_case):
        is_opened_map = {
            'one_day_closed_for_one_space_month_view': False,
            'one_day_closed_for_two_spaces_month_view': False,
            'one_day_closed_for_one_space_week_view': False,
            'one_day_closed_for_two_spaces_week_view': False,
            'weekend_closed_for_one_space_month_view': False,
            'week_closed_for_one_space_month_view': False,
        }
        return is_opened_map.get(test_case, True)

    @staticmethod
    async def _update_working_time(conn, protocol, test_case):
        space_id = protocol.availability_fields.spaces_ids[0]
        slot_from_day_number = (
            protocol.availability_fields.slot_from.isoweekday()
        )
        working_time = None

        # clear the venue working time rows
        venue_id = await conn.fetchval(
            """
            delete from working_time where venue_id in (
                select  v.venue_id
                from    venue v
                join    "space" s on v.venue_id = s.venue_id
                where   s.space_id = $1
            )
            returning venue_id;
            """,
            space_id,
        )
        assert venue_id

        if test_case not in ('weekend_closed_for_one_space_month_view',):
            # add new working time record
            working_time = await conn.fetchrow(
                """
                insert into working_time(venue_id, week_day, open_time, close_time)
                select  $1, $2, $3, $4
                returning *;
                """,
                venue_id,
                slot_from_day_number,
                540,  # 9-00
                1200,  # 20-00
            )
            assert working_time
        return working_time

    @pytest.mark.parametrize(
        'test_case',
        [
            'one_day_closed_for_one_space_month_view',
            'weekend_closed_for_one_space_month_view',
            'one_day_closed_for_two_spaces_month_view',
            'one_day_closed_for_one_space_week_view',
            'one_day_closed_for_two_spaces_week_view',
            'week_closed_for_one_space_month_view',
        ],
    )
    async def test_valid_working_slots(self, db_protocol_rollback, test_case):
        conn = db_protocol_rollback.connection

        validator = ValidWorkingSlots()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        space_ids = await self._get_space_ids(conn, test_case)
        is_month = self._get_is_month(test_case)
        is_opened = self._get_is_opened(test_case)

        extracted_spaces_availability_fields_protocol = (
            self._get_extracted_spaces_availability_fields_protocol(
                test_case, space_ids, is_month, is_opened
            )
        )
        validator.input(extracted_spaces_availability_fields_protocol)
        assert not validator.is_active()

        prepared_slots_protocol = self._get_prepared_slots_protocol(
            extracted_spaces_availability_fields_protocol
        )
        validator.input(prepared_slots_protocol)
        assert validator.is_active()

        # modify the venue working time depending on the generated slots
        venue_working_time = await self._update_working_time(
            conn, extracted_spaces_availability_fields_protocol, test_case
        )

        result = await validator.output()
        assert isinstance(result, PreparedSlotsProtocol)

        if test_case == 'one_day_closed_for_one_space_month_view':
            assert len(result.prepared_slots) == 1
            assert result.prepared_slots[0].is_opened == is_opened
            assert (
                result.prepared_slots[0].slot_from.isoweekday()
                == venue_working_time['week_day']
            )

            # check the closed slot was aligned with the venue business hours
            assert (
                result.prepared_slots[0].slot_from.hour
                == venue_working_time['open_time'] // 60
            )
            assert (
                result.prepared_slots[0].slot_to.hour
                == venue_working_time['close_time'] // 60
            )
        elif test_case == 'one_day_closed_for_two_spaces_month_view':
            assert len(result.prepared_slots) == 2
            # check the closed slot was aligned with the venue business hours
            assert (
                result.prepared_slots[0].slot_from.hour
                == venue_working_time['open_time'] // 60
            )
            assert (
                result.prepared_slots[0].slot_to.hour
                == venue_working_time['close_time'] // 60
            )
            assert (
                result.prepared_slots[1].slot_from.hour
                == venue_working_time['open_time'] // 60
            )
            assert (
                result.prepared_slots[1].slot_to.hour
                == venue_working_time['close_time'] // 60
            )
        elif test_case == 'one_day_closed_for_one_space_week_view':
            assert len(result.prepared_slots) == 1
            # check the closed slot was not aligned with the venue business hours
            assert result.prepared_slots[0].slot_from.hour == 10
            assert result.prepared_slots[0].slot_to.hour == 12
        elif test_case == 'one_day_closed_for_two_spaces_week_view':
            assert len(result.prepared_slots) == 2
            # check the closed slot was not aligned with the venue business hours
            assert result.prepared_slots[0].slot_from.hour == 10
            assert result.prepared_slots[0].slot_to.hour == 12
            assert result.prepared_slots[1].slot_from.hour == 10
            assert result.prepared_slots[1].slot_to.hour == 12
        elif test_case == 'weekend_closed_for_one_space_month_view':
            assert not result.prepared_slots
        elif test_case == 'week_closed_for_one_space_month_view':
            assert len(result.prepared_slots) == 2
            # check the closed slot was aligned with the venue business hours
            assert (
                result.prepared_slots[0].slot_from.hour
                == venue_working_time['open_time'] // 60
            )
            assert (
                result.prepared_slots[0].slot_to.hour
                == venue_working_time['close_time'] // 60
            )
            assert (
                result.prepared_slots[1].slot_from.hour
                == venue_working_time['open_time'] // 60
            )
            assert (
                result.prepared_slots[1].slot_to.hour
                == venue_working_time['close_time'] // 60
            )
