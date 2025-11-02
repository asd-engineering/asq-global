"""
backend.tests.organisation_reliability_rating.test_triggers
"""

import pytest

from backend.apps.event.types import EventTypes, EventNames, EventStatuses
from backend.tests.conftest import truncate_table
from backend.tests.event.test_notification_triggers import (
    get_notifications,
    get_tasks,
)


@pytest.mark.asyncio
class TestTriggerOrganisationRatingDecreased:
    @staticmethod
    async def _get_booking(conn):
        # get pending host approval booking
        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    organisation_reliability_rating orr on org.organisation_id = orr.organisation_id
            where   o.order_state = 'HOST_APPROVAL'::orderstates
            and     orr.score > 0
            order by random()
            limit   1;
            """
        )
        assert booking
        return booking

    @staticmethod
    async def _get_rating(conn, organisation_id):
        rating = await conn.fetchrow(
            """
            select  *
            from    organisation_reliability_rating
            where   organisation_id = $1;
            """,
            organisation_id,
        )
        assert rating
        return rating

    @pytest.mark.parametrize(
        'test_case',
        [
            'host_approval_deadline_expired',
            'rating_is_already_zero',
            'order_state_is_not_host_approval',
        ],
    )
    async def test_trigger_organisation_rating_decreased(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_booking(conn)
        initial_organisation_rating = await self._get_rating(
            conn, booking['organisation_id']
        )

        if test_case == 'rating_is_already_zero':
            await conn.execute(
                """
                update  organisation_reliability_rating orr
                set     score = 0
                where   orr.organisation_id = $1;
                """,
                booking['organisation_id'],
            )
        elif test_case == 'order_state_is_not_host_approval':
            await conn.execute(
                """
                update  "order" o
                set     order_state = 'PAYMENT_PENDING'::orderstates
                where   o.booking_id = $1;
                """,
                booking['booking_id'],
            )

        # update the order state to run the trigger
        await conn.execute(
            """
            update  "order" o
            set     order_state = 'EXPIRED'::orderstates
            where   o.booking_id = $1;
            """,
            booking['booking_id'],
        )

        # check that the organisation rating has been decreased
        new_organisation_rating = await self._get_rating(
            conn, booking['organisation_id']
        )

        if test_case == 'host_approval_deadline_expired':
            assert (
                new_organisation_rating['score']
                == initial_organisation_rating['score'] - 2
            )
        elif test_case == 'order_state_is_not_host_approval':
            assert (
                new_organisation_rating['score']
                == initial_organisation_rating['score']
            )
        else:
            assert new_organisation_rating['score'] == 0


@pytest.mark.asyncio
class TestTriggerOrganisationRatingIncreased:
    @staticmethod
    async def _get_booking(conn):
        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    organisation_reliability_rating orr on org.organisation_id = orr.organisation_id
            where   b.booking_status = 'PAID'::bookingstatuses
            and     orr.score < 10
            order by random()
            limit   1;
            """
        )
        assert booking
        return booking

    @staticmethod
    async def _get_rating(conn, organisation_id):
        rating = await conn.fetchrow(
            """
            select  *
            from    organisation_reliability_rating
            where   organisation_id = $1;
            """,
            organisation_id,
        )
        assert rating
        return rating

    @pytest.mark.parametrize(
        'test_case',
        [
            'booking_passed',
            'rating_is_already_ten',
            'booking_status_is_not_passed',
        ],
    )
    async def test_trigger_organisation_rating_increased(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_booking(conn)
        initial_organisation_rating = await self._get_rating(
            conn, booking['organisation_id']
        )

        if test_case == 'rating_is_already_ten':
            await conn.execute(
                """
                update  organisation_reliability_rating orr
                set     score = 10
                where   orr.organisation_id = $1;
                """,
                booking['organisation_id'],
            )
        elif test_case == 'booking_status_is_not_passed':
            await conn.execute(
                """
                update  booking b
                set     booking_status = 'PENDING'::bookingstatuses
                where   b.booking_id = $1;
                """,
                booking['booking_id'],
            )

        if test_case != 'booking_status_is_not_passed':
            # update the booking status to run the trigger
            await conn.execute(
                """
                update  booking b
                set     booking_status = 'PASSED'::bookingstatuses
                where   b.booking_id = $1;
                """,
                booking['booking_id'],
            )

        # check that the organisation rating has been increased
        new_organisation_rating = await self._get_rating(
            conn, booking['organisation_id']
        )

        if test_case == 'booking_passed':
            assert (
                new_organisation_rating['score']
                == initial_organisation_rating['score'] + 2
            )
        elif test_case == 'booking_status_is_not_passed':
            assert (
                new_organisation_rating['score']
                == initial_organisation_rating['score']
            )
        else:
            assert new_organisation_rating['score'] == 10


@pytest.mark.asyncio
class TestTriggerOrganisationRatingChanged:
    @staticmethod
    async def _update_rating(conn, rating, organisation_id):
        await conn.execute(
            """
            update  organisation_reliability_rating orr
            set     score = $2
            where   orr.organisation_id = $1;
            """,
            organisation_id,
            rating,
        )

    @staticmethod
    async def _get_organisation(conn):
        organisation = await conn.fetchrow(
            """
            select  o.*
            from    organisation o
            join    venue v on o.organisation_id = v.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            join    organisation_reliability_rating orr on o.organisation_id = orr.organisation_id
            where   s.is_active = true
            and     v.is_active = true
            and     orr.score > 2
            order by random()
            limit   1;
            """
        )
        assert organisation
        return organisation

    @pytest.mark.parametrize(
        'test_case',
        [
            'organisation_rating_becomes_zero',
            'organisation_rating_above_zero',
        ],
    )
    async def test_trigger_organisation_rating_changed_to_zero(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')
        organisation = await self._get_organisation(conn)

        # update the organisation rating to run the trigger
        rating = 0 if test_case == 'organisation_rating_becomes_zero' else 10
        await self._update_rating(
            conn, rating, organisation['organisation_id']
        )

        # check that the organisation locations are deactivated
        spaces = await conn.fetch(
            """
            select  s.*
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            where   o.organisation_id = $1;
            """,
            organisation['organisation_id'],
        )
        assert spaces

        for space in spaces:
            assert bool(space['is_active']) == (
                test_case == 'organisation_rating_above_zero'
            )

        locations = await conn.fetch(
            """
            select  v.*
            from    venue v
            join    organisation o on v.organisation_id = o.organisation_id
            where   o.organisation_id = $1;
            """,
            organisation['organisation_id'],
        )
        assert locations

        for location in locations:
            assert bool(location['is_active']) == (
                test_case == 'organisation_rating_above_zero'
            )

        if test_case == 'organisation_rating_becomes_zero':
            # check that actions cards are created
            notifications = await get_notifications(conn)
            assert notifications
            for notification in notifications:
                assert notification['event_type'] == EventTypes.ACTION.value
                assert (
                    notification['event_name']
                    == EventNames.ORGANISATION_BANNED.value
                )
                assert (
                    notification['event_status'] == EventStatuses.ACTIVE.value
                )
                assert not notification['is_deleted']
                assert not notification['is_read']

            # check that emails are triggered
            tasks = await get_tasks(conn)
            for task in tasks:
                assert (
                    task['event_name'] == EventNames.ORGANISATION_BANNED.value
                )

    @pytest.mark.parametrize(
        'test_case',
        [
            'organisation_rating_becomes_positive',
            'organisation_rating_becomes_positive_and_then_negative',
        ],
    )
    async def test_trigger_organisation_rating_changed_from_zero(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'event_notification')
        organisation = await self._get_organisation(conn)

        # update the organisation rating to zero
        await self._update_rating(conn, 0, organisation['organisation_id'])

        # check that actions cards are created
        notifications = await get_notifications(conn)
        assert notifications
        for notification in notifications:
            assert notification['event_type'] == EventTypes.ACTION.value
            assert (
                notification['event_name']
                == EventNames.ORGANISATION_BANNED.value
            )
            assert notification['event_status'] == EventStatuses.ACTIVE.value
            assert not notification['is_deleted']
            assert not notification['is_read']

        # update the organisation rating to positive value
        await self._update_rating(conn, 2, organisation['organisation_id'])

        # check that actions cards are performed
        notifications = await get_notifications(conn)
        assert notifications
        for notification in notifications:
            assert notification['event_type'] == EventTypes.ACTION.value
            assert (
                notification['event_name']
                == EventNames.ORGANISATION_BANNED.value
            )
            assert (
                notification['event_status'] == EventStatuses.PERFORMED.value
            )
            assert notification['is_deleted']
            assert notification['is_read']

        if (
            test_case
            == 'organisation_rating_becomes_positive_and_then_negative'
        ):
            # update the organisation rating to zero again
            await self._update_rating(conn, 0, organisation['organisation_id'])
            notifications = await get_notifications(conn)
            assert notifications

            # check at least one notification has EventStatuses.ACTIVE.value
            assert any(
                notification['event_status'] == EventStatuses.ACTIVE.value
                for notification in notifications
            )

    async def test_trigger_organisation_rating_drops_to_two(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')
        organisation = await self._get_organisation(conn)

        # update the organisation rating to 2
        await self._update_rating(conn, 2, organisation['organisation_id'])

        # check that notifications cards are created
        notifications = await get_notifications(conn)
        assert notifications
        for notification in notifications:
            assert notification['event_type'] == EventTypes.NOTIFICATION.value
            assert (
                notification['event_name']
                == EventNames.ORGANISATION_RATING_CRITICAL.value
            )
            assert (
                notification['event_status'] == EventStatuses.PERFORMED.value
            )
            assert not notification['is_deleted']
            assert not notification['is_read']

        # check that emails are triggered
        tasks = await get_tasks(conn)
        for task in tasks:
            assert (
                task['event_name']
                == EventNames.ORGANISATION_RATING_CRITICAL.value
            )

        # update the organisation rating to higher value
        await self._update_rating(conn, 4, organisation['organisation_id'])

        # check that notifications cards are removed
        notifications = await get_notifications(conn)
        assert notifications
        for notification in notifications:
            assert notification['event_type'] == EventTypes.NOTIFICATION.value
            assert (
                notification['event_name']
                == EventNames.ORGANISATION_RATING_CRITICAL.value
            )
            assert (
                notification['event_status'] == EventStatuses.PERFORMED.value
            )
            assert notification['is_deleted']
            assert notification['is_read']
