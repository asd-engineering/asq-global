"""
backend.tests.event.test_notification_triggers
"""

import enum

from asyncio import sleep
from collections import Counter

import pytest
from buildpg import V, funcs

from backend.apps.booking.types import BookingStatusTypes, BookingTypes
from backend.apps.event.types import EventNames, EventTypes, EventStatuses
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.apps.order_item.types import OrderItemStatuses
from backend.apps.role.role_type import RoleType
from backend.tests.conftest import truncate_table


async def get_notifications(conn):
    return await conn.fetch(
        """
        select * from event_notification order by ts_created;
        """
    )


async def get_tasks(conn):
    return await conn.fetch(
        """
        select * from task_queue;
        """
    )


async def make_prospect_booking(conn, booking_id):
    await conn.execute(
        """
        update  booking b
        set     booking_meta = '{"is_prospect_booking": true}'::jsonb
        where   booking_id = $1;
        """,
        booking_id,
    )


async def disable_notification(conn, account_id, event_name):
    await conn.execute(
        """
        update  rel_account_event rae
        set     is_enabled = false
        from    account a
        join    "event" e on true
        where   rae.account_id = a.account_id
        and     rae.event_id = e.event_id
        and     e.event_name = $2
        and     a.account_id = $1;
        """,
        account_id,
        event_name,
    )


@pytest.mark.asyncio
class TestNotificationTriggers:
    @staticmethod
    async def _get_initial_events_table_len(
        db_protocol_rollback, only_inserts=True
    ):
        where = funcs.AND(
            V('ts_updated').is_(V('null')) if only_inserts else V('true'),
            V('event_name') != 'day_overview',
        )

        conn = db_protocol_rollback.connection
        initial_len = await conn.fetchval_b(
            """
            select  count(1)
            from    event_notification
            where   :where;
            """,
            where=where,
        )
        assert initial_len is not None
        return initial_len

    @staticmethod
    async def _get_current_event_notification_table_records(
        db_protocol_rollback, only_inserts=True
    ):
        # where = V('ts_updated').is_(V('null')) if only_inserts else V('true')
        where = funcs.AND(
            V('ts_updated').is_(V('null')) if only_inserts else V('true'),
            V('event_name') != 'day_overview',
        )

        conn = db_protocol_rollback.connection
        current_records = await conn.fetch_b(
            """
            select  booking_id, event_name, account_id
            from    event_notification
            where   :where;
            """,
            where=where,
        )
        assert current_records
        return current_records

    async def test_booking_passed(self, db_protocol_rollback):
        # get initial event_notification table length
        initial_len = await self._get_initial_events_table_len(
            db_protocol_rollback
        )

        # Make random booking passed
        conn = db_protocol_rollback.connection
        booking_id = await conn.fetchval(
            """
            with _not_passed_booking as (
                select  booking_id
                from    booking
                where   booking_status = 'PAID'::bookingstatuses
                limit   1
            ),
            _updated_booking as (
                update      booking b
                set         booking_status = 'PASSED'::bookingstatuses
                ,           ts_updated = now()
                from        _not_passed_booking b2
                where       b.booking_id = b2.booking_id
            )
            update      "order" o
            set         order_status = 'PAID'::orderstatuses
            ,           order_state = 'PAID'::orderstates
            ,           ts_updated = now()
            from        _not_passed_booking b
            where       o.booking_id = b.booking_id
            returning   b.booking_id;
            """
        )
        assert booking_id

        # get current event_notification table records
        current_records = (
            await self._get_current_event_notification_table_records(
                db_protocol_rollback
            )
        )
        assert booking_id in (
            record.get('booking_id') for record in current_records
        )
        current_len = len(current_records)
        assert current_len > initial_len

    async def test_change_event_type_expired_payment(
        self, db_protocol_rollback
    ):
        # get initial event_notification table length
        initial_len = await self._get_initial_events_table_len(
            db_protocol_rollback, only_inserts=False
        )

        # Make booking request been declined by a vendor
        conn = db_protocol_rollback.connection
        booking_id = await conn.fetchval(
            """
            with _random_booking as (
                select  b.booking_id
                from    booking b
                order by random()
                limit   1
            ),
            _updated_booking as (
                update      booking b
                set         booking_status = 'PENDING'
                ,           booking_type = 'DIRECT'
                from        _random_booking b2
                where       b.booking_id = b2.booking_id
            )
            update      "order" o
            set         order_state = 'PAYMENT_PENDING',
                        order_status = 'PENDING'
            from        _random_booking b
            where       o.booking_id = b.booking_id
            returning   o.booking_id;
            """
        )
        assert booking_id

        expire_booking_id = await conn.fetchval(
            """
            update      "order"o
            set         order_status = 'EXPIRED'
            where       o.booking_id = $1
            returning   o.booking_id;
            """,
            booking_id,
        )
        assert expire_booking_id

        # get current event_notification table records
        current_records = (
            await self._get_current_event_notification_table_records(
                db_protocol_rollback, only_inserts=False
            )
        )

        current_len = len(current_records)
        assert current_len > initial_len
        assert booking_id in (
            record.get('booking_id') for record in current_records
        )

    @staticmethod
    async def _create_account_organisation_role(db_protocol_rollback):
        # Make booking request been declined by a vendor
        conn = db_protocol_rollback.connection
        role = await conn.fetchrow(
            """
            select  r.*
            from    "role" r
            where   r.role_type = 'OWNER'
            order   by random();
            """
        )
        account_id = await conn.fetchval(
            """
            select      a.account_id
            from        account a
            left join   account_organisation_role aor on a.account_id = aor.account_id
            where       aor.account_id is null
            order by    random()
            limit       1;
            """
        )
        organisation_id = await conn.fetchval(
            """
            select o.organisation_id from organisation o
            left join venue v on o.organisation_id = v.organisation_id
            where v.venue_id is null;
            """
        )

        created_aor = await conn.fetchrow(
            """
            insert into account_organisation_role(
                    account_id
                ,   organisation_id
                ,   role_id)
            values      ($1, $2, $3)
            returning   account_id, organisation_id, role_id;
            """,
            account_id,
            organisation_id,
            role.get('role_id'),
        )

        return created_aor

    @staticmethod
    async def _create_first_venue(db_protocol_rollback, created_aor):
        conn = db_protocol_rollback.connection
        organisation_id = created_aor.get('organisation_id')
        assert organisation_id

        venue = await conn.fetchrow(
            """
            with inserted_venue as (
                insert into venue
                    (venue_name
                    ,   venue_description
                    ,   geo_id
                    ,   organisation_id
                    ,   contact_name
                    ,   contact_phone
                    ,   contact_email)
                select  venue_name
                ,       venue_description
                ,       geo_id
                ,       $1::integer
                ,       contact_name
                ,       contact_phone
                ,       contact_email
                from    venue
                limit   1
                returning *)
            select i.*
            from inserted_venue i;
            """,
            organisation_id,
        )
        return venue

    async def test_first_space_created(self, db_protocol_rollback):
        # get initial event_notification table length
        initial_len = await self._get_initial_events_table_len(
            db_protocol_rollback, only_inserts=False
        )

        created_aor = await self._create_account_organisation_role(
            db_protocol_rollback
        )
        assert created_aor

        venue = await self._create_first_venue(
            db_protocol_rollback, created_aor
        )
        assert venue

        # get current event_notification table records
        current_records = (
            await self._get_current_event_notification_table_records(
                db_protocol_rollback, only_inserts=False
            )
        )

        current_len = len(current_records)
        assert current_len > initial_len
        assert 'first_space_created' in (
            record.get('event_name') for record in current_records
        )


@pytest.mark.asyncio
class TestBookingCancelledByCustomerNotification:
    @staticmethod
    async def _get_random_booking(conn):
        booking = await conn.fetchrow(
            """
            select  b.booking_id
            ,       o.order_id
            ,       org.organisation_id
            ,       booker.account_id as booker_id
            ,       vendor.account_id as vendor_id
            ,       s.space_id
            ,       v.venue_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'booker'
            join    account as booker on rba.account_id = booker.account_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    account as vendor on aor.account_id = vendor.account_id
            join    "role" r on aor.role_id = r.role_id
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            where   b.booking_type = 'DIRECT'::bookingtypes
            and     b.booking_status = 'PENDING'::bookingstatuses
            and     r.role_type = 'OWNER'
            order by random()
            limit   1;
            """
        )
        assert booking
        return booking

    @staticmethod
    async def _add_team_member(conn, booking):
        team_member_id = await conn.fetchval(
            """
            with _account as (
                select  a.account_id
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                order by random()
                limit   1
            )
            insert into account_organisation_role(account_id, organisation_id, role_id)
            select  a.account_id
            ,       $1
            ,       2
            from    _account a
            returning account_id;
            """,
            booking['organisation_id'],
        )
        assert team_member_id
        return team_member_id

    async def test_unpaid_booking_request_canceled(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        vendor_id = booking['vendor_id']

        team_member_id = await self._add_team_member(conn, booking)

        # prepare booking relations
        order_status = await conn.fetchval(
            """
            with updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PENDING'::orderitemstatuses
                where   oi.order_id = $3
            ),
            updated_booking as (
                update  booking b
                set     is_afterpay_requested = false
                ,       organisation_id = $1
                ,       booking_type = 'REQUEST'::bookingtypes
                ,       booking_status = 'PENDING'::bookingstatuses
                where   b.booking_id = $2
            )
            update  "order" o
            set     order_status = 'PENDING'::orderstatuses
            ,       order_state = 'HOST_APPROVAL'::orderstates
            where   o.order_id = $3
            returning order_status;
            """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PENDING.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # cancel the paid post payment booking with refund
        new_order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'CANCELLED'::orderstatuses
            ,           order_state = 'CLOSED_BY_CUSTOMER'::orderstates
            where       o.order_id = $2
            returning   o.order_status;
            """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.CANCELLED.value

        notifications = await get_notifications(conn)
        # check the notifications are created for the correct users
        notification_account_ids = [
            notification['account_id'] for notification in notifications
        ]
        assert len(notifications) == 2  # vendor and team member
        assert sorted(notification_account_ids) == sorted(
            [vendor_id, team_member_id]
        )

        # check the notifications structure
        for notification in notifications:
            assert (
                notification['event_name']
                == EventNames.BOOKING_REQUEST_CANCELLED.value
            )
            assert notification['event_type'] == EventTypes.NOTIFICATION.value

        tasks = await get_tasks(conn)
        assert len(tasks) == 2  # email task for vendor and team member
        for task in tasks:
            assert (
                task['event_name']
                == EventNames.BOOKING_REQUEST_CANCELLED.value
            )

    async def test_paid_booking_request_canceled_without_refund(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        vendor_id = booking['vendor_id']

        team_member_id = await self._add_team_member(conn, booking)

        # prepare booking relations
        order_status = await conn.fetchval(
            """
            with updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PAID'::orderitemstatuses
                where   oi.order_id = $3
            ),
            updated_booking as (
                update  booking b
                set     is_afterpay_requested = false
                ,       organisation_id = $1
                ,       booking_type = 'REQUEST'::bookingtypes
                ,       booking_status = 'PAID'::bookingstatuses
                where   b.booking_id = $2
            )
            update  "order" o
            set     order_status = 'PAID'::orderstatuses
            ,       order_state = 'PAID'::orderstates
            ,       ts_order_cancellation_dl = now() - interval '1 hour'
            where   o.order_id = $3
            returning order_status;
            """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PAID.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # cancel the paid post payment booking with refund
        new_order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'PAID'::orderstatuses
            ,           order_state = 'CLOSED_BY_CUSTOMER'::orderstates
            where       o.order_id = $2
            returning   o.order_status;
            """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.PAID.value

        notifications = await get_notifications(conn)
        # check the notifications are created for the correct users
        notification_account_ids = [
            notification['account_id'] for notification in notifications
        ]
        assert len(notifications) == 2  # vendor and team member
        assert sorted(notification_account_ids) == sorted(
            [vendor_id, team_member_id]
        )

        # check the notifications structure
        for notification in notifications:
            assert (
                notification['event_name']
                == EventNames.BOOKING_CANCELED_BY_CUSTOMER.value
            )
            assert notification['event_type'] == EventTypes.NOTIFICATION.value

        tasks = await get_tasks(conn)
        assert len(tasks) == 2  # email task for vendor and team member
        for task in tasks:
            assert (
                task['event_name']
                == EventNames.BOOKING_CANCELED_BY_CUSTOMER_WITHOUT_REFUND.value
            )

    async def test_paid_booking_request_canceled_with_refund(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        vendor_id = booking['vendor_id']

        team_member_id = await self._add_team_member(conn, booking)

        # prepare booking relations
        order_status = await conn.fetchval(
            """
            with updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PAID'::orderitemstatuses
                where   oi.order_id = $3
            ),
            updated_booking as (
                update  booking b
                set     is_afterpay_requested = false
                ,       organisation_id = $1
                ,       booking_type = 'REQUEST'::bookingtypes
                ,       booking_status = 'PAID'::bookingstatuses
                where   b.booking_id = $2
            )
            update  "order" o
            set     order_status = 'PAID'::orderstatuses
            ,       order_state = 'PAID'::orderstates
            ,       ts_order_cancellation_dl = now() + interval '1 hour'
            where   o.order_id = $3
            returning order_status;
            """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PAID.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # cancel the paid post payment booking with refund
        new_order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'REFUNDED'::orderstatuses
            ,           order_state = 'CLOSED_BY_CUSTOMER'::orderstates
            where       o.order_id = $2
            returning   o.order_status;
            """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.REFUNDED.value

        notifications = await get_notifications(conn)
        # check the notifications are created for the correct users
        notification_account_ids = [
            notification['account_id'] for notification in notifications
        ]
        assert len(notifications) == 2  # vendor and team member
        assert sorted(notification_account_ids) == sorted(
            [vendor_id, team_member_id]
        )

        # check the notifications structure
        for notification in notifications:
            assert (
                notification['event_name']
                == EventNames.BOOKING_CANCELED_BY_CUSTOMER_WITH_REFUND.value
            )
            assert notification['event_type'] == EventTypes.NOTIFICATION.value

        tasks = await get_tasks(conn)
        assert len(tasks) == 2  # email task for vendor and team member
        for task in tasks:
            assert (
                task['event_name']
                == EventNames.BOOKING_CANCELED_BY_CUSTOMER_WITH_REFUND.value
            )

    async def test_unpaid_direct_booking_canceled(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        vendor_id = booking['vendor_id']

        team_member_id = await self._add_team_member(conn, booking)

        # prepare booking relations
        order_status = await conn.fetchval(
            """
            with updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PENDING'::orderitemstatuses
                where   oi.order_id = $3
            ),
            updated_booking as (
                update  booking b
                set     is_afterpay_requested = false
                ,       organisation_id = $1
                ,       booking_type = 'DIRECT'::bookingtypes
                ,       booking_status = 'PENDING'::bookingstatuses
                where   b.booking_id = $2
            )
            update  "order" o
            set     order_status = 'PENDING'::orderstatuses
            ,       order_state = 'PAYMENT_PENDING'::orderstates
            where   o.order_id = $3
            returning order_status;
            """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PENDING.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # cancel the paid post payment booking with refund
        new_order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'CANCELLED'::orderstatuses
            ,           order_state = 'CLOSED_BY_CUSTOMER'::orderstates
            where       o.order_id = $2
            returning   o.order_status;
            """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.CANCELLED.value

        notifications = await get_notifications(conn)
        # check the notifications are created for the correct users
        notification_account_ids = [
            notification['account_id'] for notification in notifications
        ]
        assert len(notifications) == 2  # vendor and team member
        assert sorted(notification_account_ids) == sorted(
            [vendor_id, team_member_id]
        )

        # check the notifications structure
        for notification in notifications:
            assert (
                notification['event_name']
                == EventNames.BOOKING_CANCELED_BY_CUSTOMER.value
            )
            assert notification['event_type'] == EventTypes.NOTIFICATION.value

        tasks = await get_tasks(conn)
        assert not tasks

    async def test_paid_direct_booking_canceled_without_refund(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        vendor_id = booking['vendor_id']

        team_member_id = await self._add_team_member(conn, booking)

        # prepare booking relations
        order_status = await conn.fetchval(
            """
            with updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PAID'::orderitemstatuses
                where   oi.order_id = $3
            ),
            updated_booking as (
                update  booking b
                set     is_afterpay_requested = false
                ,       organisation_id = $1
                ,       booking_type = 'DIRECT'::bookingtypes
                ,       booking_status = 'PAID'::bookingstatuses
                where   b.booking_id = $2
            )
            update  "order" o
            set     order_status = 'PAID'::orderstatuses
            ,       order_state = 'PAID'::orderstates
            ,       ts_order_cancellation_dl = now() - interval '1 hour'
            where   o.order_id = $3
            returning order_status;
            """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PAID.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # cancel the paid post payment booking with refund
        new_order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'PAID'::orderstatuses
            ,           order_state = 'CLOSED_BY_CUSTOMER'::orderstates
            where       o.order_id = $2
            returning   o.order_status;
            """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.PAID.value

        notifications = await get_notifications(conn)
        # check the notifications are created for the correct users
        notification_account_ids = [
            notification['account_id'] for notification in notifications
        ]
        assert len(notifications) == 2  # vendor and team member
        assert sorted(notification_account_ids) == sorted(
            [vendor_id, team_member_id]
        )

        # check the notifications structure
        for notification in notifications:
            assert (
                notification['event_name']
                == EventNames.BOOKING_CANCELED_BY_CUSTOMER.value
            )
            assert notification['event_type'] == EventTypes.NOTIFICATION.value

        tasks = await get_tasks(conn)
        assert len(tasks) == 2  # email task for vendor and team member
        for task in tasks:
            assert (
                task['event_name']
                == EventNames.BOOKING_CANCELED_BY_CUSTOMER_WITHOUT_REFUND.value
            )

    async def test_paid_direct_booking_canceled_with_refund(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        vendor_id = booking['vendor_id']

        team_member_id = await self._add_team_member(conn, booking)

        # prepare booking relations
        order_status = await conn.fetchval(
            """
            with updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PAID'::orderitemstatuses
                where   oi.order_id = $3
            ),
            updated_booking as (
                update  booking b
                set     is_afterpay_requested = false
                ,       organisation_id = $1
                ,       booking_type = 'DIRECT'::bookingtypes
                ,       booking_status = 'PAID'::bookingstatuses
                where   b.booking_id = $2
            )
            update  "order" o
            set     order_status = 'PAID'::orderstatuses
            ,       order_state = 'PAID'::orderstates
            ,       ts_order_cancellation_dl = now() + interval '1 hour'
            where   o.order_id = $3
            returning order_status;
            """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PAID.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # cancel the paid post payment booking with refund
        new_order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'REFUNDED'::orderstatuses
            ,           order_state = 'CLOSED_BY_CUSTOMER'::orderstates
            where       o.order_id = $2
            returning   o.order_status;
            """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.REFUNDED.value

        notifications = await get_notifications(conn)
        # check the notifications are created for the correct users
        notification_account_ids = [
            notification['account_id'] for notification in notifications
        ]
        assert len(notifications) == 2  # vendor and team member
        assert sorted(notification_account_ids) == sorted(
            [vendor_id, team_member_id]
        )

        # check the notifications structure
        for notification in notifications:
            assert (
                notification['event_name']
                == EventNames.BOOKING_CANCELED_BY_CUSTOMER_WITH_REFUND.value
            )
            assert notification['event_type'] == EventTypes.NOTIFICATION.value

        tasks = await get_tasks(conn)
        assert len(tasks) == 2  # email task for vendor and team member
        for task in tasks:
            assert (
                task['event_name']
                == EventNames.BOOKING_CANCELED_BY_CUSTOMER_WITH_REFUND.value
            )

    async def test_vendor_has_disabled_notifications(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        vendor_id = booking['vendor_id']

        # prepare booking relations
        order_status = await conn.fetchval(
            """
            with updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PAID'::orderitemstatuses
                where   oi.order_id = $3
            ),
            updated_booking as (
                update  booking b
                set     is_afterpay_requested = false
                ,       organisation_id = $1
                ,       booking_type = 'DIRECT'::bookingtypes
                ,       booking_status = 'PAID'::bookingstatuses
                where   b.booking_id = $2
            )
            update  "order" o
            set     order_status = 'PAID'::orderstatuses
            ,       order_state = 'PAID'::orderstates
            ,       ts_order_cancellation_dl = now() + interval '1 hour'
            where   o.order_id = $3
            returning order_status;
            """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PAID.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        await disable_notification(
            conn, vendor_id, 'booking_cancelled_by_customer_with_refund'
        )

        # cancel the paid post payment booking with refund
        new_order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'REFUNDED'::orderstatuses
            ,           order_state = 'CLOSED_BY_CUSTOMER'::orderstates
            where       o.order_id = $2
            returning   o.order_status;
            """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.REFUNDED.value

        notifications = await get_notifications(conn)
        assert not notifications

        tasks = await get_tasks(conn)
        assert not tasks

    async def test_change_request_canceled(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        space_id = booking['space_id']
        venue_id = booking['venue_id']

        await self._add_team_member(conn, booking)

        # prepare booking relations
        order_status = await conn.fetchval(
            """
            with updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PENDING'::orderitemstatuses
                where   oi.order_id = $3
            ),
            updated_booking as (
                update  booking b
                set     is_afterpay_requested = false
                ,       organisation_id = $1
                ,       booking_type = 'REQUEST'::bookingtypes
                ,       booking_status = 'PENDING'::bookingstatuses
                ,       origin_id = (
                            select  b2.booking_id
                            from    booking b2
                            where   b2.booking_id != $2
                            order by random()
                            limit   1
                        )
                ,       is_on_change_mode = true
                where   b.booking_id = $2
            )
            update  "order" o
            set     order_status = 'PENDING'::orderstatuses
            ,       order_state = 'HOST_APPROVAL'::orderstates
            ,       is_on_change_mode = true
            where   o.order_id = $3
            returning order_status;
            """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PENDING.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # insert `change_request_created_for_host` action cards, they must be set as expired by the trigger
        await conn.execute(
            """
            insert into event_notification(
                account_id, venue_id, space_id, organisation_id, booking_id, event_type, event_status, event_name
            )
            select  a.account_id
            ,       $1
            ,       $2
            ,       $3
            ,       $4
            ,       'ACTION'::eventtypes
            ,       'ACTIVE'::eventstatuses
            ,       'change_request_created_for_host'::eventnames
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            where   b.booking_id = $4;
            """,
            venue_id,
            space_id,
            organisation_id,
            booking_id,
        )

        new_order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                ,           is_deleted = true
                ,           is_on_change_mode = false
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'CANCELLED'::orderstatuses
            ,           order_state = 'CLOSED_BY_CUSTOMER'::orderstates
            ,           is_on_change_mode = false
            where       o.order_id = $2
            returning   o.order_status;
            """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.CANCELLED.value

        notifications = await get_notifications(conn)
        assert len(notifications) == 4

        # check the notifications structure
        for notification in notifications:
            if notification.get('event_type') == EventTypes.NOTIFICATION.value:
                assert (
                    notification['event_name']
                    == EventNames.CHANGE_REQUEST_CANCELLED_BY_CUSTOMER.value
                )
            else:
                assert (
                    notification['event_name']
                    == EventNames.CHANGE_REQUEST_CREATED_FOR_HOST.value
                )
                assert (
                    notification['event_status'] == EventStatuses.EXPIRED.value
                )
                assert notification['is_deleted']

        tasks = await get_tasks(conn)
        assert len(tasks) == 2  # email task for vendor and team member
        for task in tasks:
            assert (
                task['event_name']
                == EventNames.CHANGE_REQUEST_CANCELLED_BY_CUSTOMER.value
            )


@pytest.mark.asyncio
class TestBookingCancelledByVendorNotification:
    @staticmethod
    async def _get_random_booking(conn):
        booking = await conn.fetchrow(
            """
            select  b.booking_id
            ,       o.order_id
            ,       org.organisation_id
            ,       booker.account_id as booker_id
            ,       vendor.account_id as vendor_id
            ,       s.space_id
            ,       v.venue_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'booker'
            join    account as booker on rba.account_id = booker.account_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    account as vendor on aor.account_id = vendor.account_id
            join    "role" r on aor.role_id = r.role_id
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            where   b.booking_type = 'DIRECT'::bookingtypes
            and     b.booking_status = 'PENDING'::bookingstatuses
            and     r.role_type = 'OWNER'
            order by random()
            limit   1;
            """
        )
        assert booking
        return booking

    @staticmethod
    async def _add_payer(conn, booking):
        payer_id = await conn.fetchval(
            """
            with _account as (
                select  a.account_id
                from    account a
                left join rel_booking_account rba on a.account_id = rba.account_id
                where   rba.account_id is null
                order by random()
                limit   1
            )
            insert into rel_booking_account(account_id, booking_id, relation_type)
            select  a.account_id
            ,       $1
            ,       'payer'::bookingaccountrelationtypes
            from    _account a
            returning account_id;
            """,
            booking['booking_id'],
        )
        assert payer_id
        return payer_id

    async def test_post_payment_booking_canceled_with_refund(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        booker_id = booking['booker_id']

        payer_id = await self._add_payer(conn, booking)

        # prepare booking relations
        order_status = await conn.fetchval(
            """
            with updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PAID'::orderitemstatuses
                where   oi.order_id = $3
            ),
            updated_booking as (
                update  booking b
                set     is_afterpay_requested = true
                ,       organisation_id = $1
                ,       booking_type = 'REQUEST'::bookingtypes
                ,       booking_status = 'PAID'::bookingstatuses
                where   b.booking_id = $2
            )
            update  "order" o
            set     order_status = 'PAID'::orderstatuses
            ,       order_state = 'PAID'::orderstates
            ,       ts_order_cancellation_dl = now() + interval '1 hour'
            where   o.order_id = $3
            returning order_status;
            """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PAID.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # cancel the paid post payment booking with refund
        new_order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'REFUNDED'::orderstatuses
            ,           order_state = 'CLOSED_BY_HOST'::orderstates
            where       o.order_id = $2
            returning   o.order_status;
            """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.REFUNDED.value

        notifications = await get_notifications(conn)
        # check the notifications are created for the correct users
        notification_account_ids = [
            notification['account_id'] for notification in notifications
        ]
        assert len(notifications) == 2  # booker and payer
        assert sorted(notification_account_ids) == sorted(
            [booker_id, payer_id]
        )

        # check the notifications structure
        for notification in notifications:
            assert (
                notification['event_name']
                == EventNames.BOOKING_CANCELED_BY_HOST.value
            )
            assert notification['event_type'] == EventTypes.NOTIFICATION.value

        tasks = await get_tasks(conn)
        assert len(tasks) == 2  # booker and payer
        for task in tasks:
            assert (
                task['event_name'] == EventNames.BOOKING_CANCELED_BY_HOST.value
            )

    async def test_post_payment_booking_canceled_without_refund(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        booker_id = booking['booker_id']

        payer_id = await self._add_payer(conn, booking)

        # prepare booking relations
        order_status = await conn.fetchval(
            """
            with updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PAID'::orderitemstatuses
                where   oi.order_id = $3
            ),
            updated_booking as (
                update  booking b
                set     is_afterpay_requested = true
                ,       organisation_id = $1
                ,       booking_type = 'REQUEST'::bookingtypes
                ,       booking_status = 'PAID'::bookingstatuses
                where   b.booking_id = $2
            )
            update  "order" o
            set     order_status = 'PAID'::orderstatuses
            ,       order_state = 'PAID'::orderstates
            ,       ts_order_cancellation_dl = now() - interval '1 hour'
            where   o.order_id = $3
            returning order_status;
            """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PAID.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # cancel the paid post payment booking with refund
        new_order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_state = 'CLOSED_BY_HOST'::orderstates
            where       o.order_id = $2
            returning   o.order_status;
            """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.PAID.value

        notifications = await get_notifications(conn)
        # check the notifications are created for the correct users
        notification_account_ids = [
            notification['account_id'] for notification in notifications
        ]
        assert len(notifications) == 2  # booker and payer
        assert sorted(notification_account_ids) == sorted(
            [booker_id, payer_id]
        )

        # check the notifications structure
        for notification in notifications:
            assert (
                notification['event_name']
                == EventNames.BOOKING_CANCELED_BY_HOST.value
            )
            assert notification['event_type'] == EventTypes.NOTIFICATION.value

        tasks = await get_tasks(conn)
        assert not tasks

    async def test_unpaid_post_payment_booking_canceled(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        booker_id = booking['booker_id']

        # prepare booking relations
        order_status = await conn.fetchval(
            """
            with updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PENDING'::orderitemstatuses
                where   oi.order_id = $3
            ),
            updated_booking as (
                update  booking b
                set     is_afterpay_requested = true
                ,       organisation_id = $1
                ,       booking_type = 'REQUEST'::bookingtypes
                ,       booking_status = 'PENDING'::bookingstatuses
                where   b.booking_id = $2
            )
            update  "order" o
            set     order_status = 'PENDING'::orderstatuses
            ,       order_state = 'PAYMENT_PENDING'::orderstates
            ,       ts_order_cancellation_dl = now() + interval '1 hour'
            where   o.order_id = $3
            returning order_status;
            """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PENDING.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # cancel the paid post payment booking with refund
        new_order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_state = 'CLOSED_BY_HOST'::orderstates
            ,           order_status = 'CANCELLED'::orderstatuses
            where       o.order_id = $2
            returning   o.order_status;
            """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.CANCELLED.value

        notifications = await get_notifications(conn)
        # check the notifications are created for the correct users
        notification_account_ids = [
            notification['account_id'] for notification in notifications
        ]
        assert len(notifications) == 1  # booker
        assert sorted(notification_account_ids) == sorted([booker_id])

        # check the notifications structure
        for notification in notifications:
            assert (
                notification['event_name']
                == EventNames.BOOKING_CANCELED_BY_HOST.value
            )
            assert notification['event_type'] == EventTypes.NOTIFICATION.value

        tasks = await get_tasks(conn)
        assert len(tasks) == 1  # booker
        for task in tasks:
            assert (
                task['event_name']
                == EventNames.BOOKING_REQUEST_CANCELLED.value
            )

    async def test_unpaid_booking_request_canceled(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        booker_id = booking['booker_id']

        # prepare booking relations
        order_status = await conn.fetchval(
            """
            with updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PENDING'::orderitemstatuses
                where   oi.order_id = $3
            ),
            updated_booking as (
                update  booking b
                set     is_afterpay_requested = false
                ,       organisation_id = $1
                ,       booking_type = 'REQUEST'::bookingtypes
                ,       booking_status = 'PENDING'::bookingstatuses
                where   b.booking_id = $2
            )
            update  "order" o
            set     order_status = 'PENDING'::orderstatuses
            ,       order_state = 'HOST_APPROVAL'::orderstates
            where   o.order_id = $3
            returning order_status;
            """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PENDING.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # cancel the paid post payment booking with refund
        new_order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'CANCELLED'::orderstatuses
            ,           order_state = 'CLOSED_BY_HOST'::orderstates
            where       o.order_id = $2
            returning   o.order_status;
            """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.CANCELLED.value

        notifications = await get_notifications(conn)
        # check the notifications are created for the correct users
        notification_account_ids = [
            notification['account_id'] for notification in notifications
        ]
        assert len(notifications) == 1  # booker
        assert sorted(notification_account_ids) == sorted([booker_id])

        # check the notifications structure
        for notification in notifications:
            assert (
                notification['event_name']
                == EventNames.BOOKING_CANCELED_BY_HOST.value
            )
            assert notification['event_type'] == EventTypes.NOTIFICATION.value

        tasks = await get_tasks(conn)
        assert len(tasks) == 1  # booker
        for task in tasks:
            assert (
                task['event_name']
                == EventNames.BOOKING_REQUEST_CANCELLED.value
            )

    async def test_paid_booking_request_canceled_with_refund(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        booker_id = booking['booker_id']

        payer_id = await self._add_payer(conn, booking)

        # prepare booking relations
        order_status = await conn.fetchval(
            """
            with updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PAID'::orderitemstatuses
                where   oi.order_id = $3
            ),
            updated_booking as (
                update  booking b
                set     is_afterpay_requested = false
                ,       organisation_id = $1
                ,       booking_type = 'REQUEST'::bookingtypes
                ,       booking_status = 'PAID'::bookingstatuses
                where   b.booking_id = $2
            )
            update  "order" o
            set     order_status = 'PAID'::orderstatuses
            ,       order_state = 'PAID'::orderstates
            ,       ts_order_cancellation_dl = now() + interval '1 hour'
            where   o.order_id = $3
            returning order_status;
            """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PAID.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # cancel the paid post payment booking with refund
        new_order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'REFUNDED'::orderstatuses
            ,           order_state = 'CLOSED_BY_HOST'::orderstates
            where       o.order_id = $2
            returning   o.order_status;
            """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.REFUNDED.value

        notifications = await get_notifications(conn)
        # check the notifications are created for the correct users
        notification_account_ids = [
            notification['account_id'] for notification in notifications
        ]
        assert len(notifications) == 2  # booker and payer
        assert sorted(notification_account_ids) == sorted(
            [booker_id, payer_id]
        )

        # check the notifications structure
        for notification in notifications:
            assert (
                notification['event_name']
                == EventNames.BOOKING_CANCELED_BY_HOST.value
            )
            assert notification['event_type'] == EventTypes.NOTIFICATION.value

        tasks = await get_tasks(conn)
        assert len(tasks) == 2  # booker and payer
        for task in tasks:
            assert (
                task['event_name'] == EventNames.BOOKING_CANCELED_BY_HOST.value
            )

    async def test_paid_direct_booking_canceled_with_refund(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        booker_id = booking['booker_id']

        payer_id = await self._add_payer(conn, booking)

        # prepare booking relations
        order_status = await conn.fetchval(
            """
            with updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PAID'::orderitemstatuses
                where   oi.order_id = $3
            ),
            updated_booking as (
                update  booking b
                set     is_afterpay_requested = false
                ,       organisation_id = $1
                ,       booking_type = 'DIRECT'::bookingtypes
                ,       booking_status = 'PAID'::bookingstatuses
                where   b.booking_id = $2
            )
            update  "order" o
            set     order_status = 'PAID'::orderstatuses
            ,       order_state = 'PAID'::orderstates
            ,       ts_order_cancellation_dl = now() + interval '1 hour'
            where   o.order_id = $3
            returning order_status;
            """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PAID.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # cancel the paid post payment booking with refund
        new_order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'REFUNDED'::orderstatuses
            ,           order_state = 'CLOSED_BY_HOST'::orderstates
            where       o.order_id = $2
            returning   o.order_status;
            """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.REFUNDED.value

        notifications = await get_notifications(conn)
        # check the notifications are created for the correct users
        notification_account_ids = [
            notification['account_id'] for notification in notifications
        ]
        assert len(notifications) == 2  # booker and payer
        assert sorted(notification_account_ids) == sorted(
            [booker_id, payer_id]
        )

        # check the notifications structure
        for notification in notifications:
            assert (
                notification['event_name']
                == EventNames.BOOKING_CANCELED_BY_HOST.value
            )
            assert notification['event_type'] == EventTypes.NOTIFICATION.value

        tasks = await get_tasks(conn)
        assert len(tasks) == 2  # booker and payer
        for task in tasks:
            assert (
                task['event_name'] == EventNames.BOOKING_CANCELED_BY_HOST.value
            )

    async def test_change_request_canceled(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_random_booking(conn)
        booking_id = booking['booking_id']
        order_id = booking['order_id']
        organisation_id = booking['organisation_id']
        space_id = booking['space_id']
        venue_id = booking['venue_id']

        # prepare booking relations
        order_status = await conn.fetchval(
            """
                with updated_order_items as (
                    update  order_item oi
                    set     order_item_status = 'PENDING'::orderitemstatuses
                    where   oi.order_id = $3
                ),
                updated_booking as (
                    update  booking b
                    set     is_afterpay_requested = false
                    ,       organisation_id = $1
                    ,       booking_type = 'REQUEST'::bookingtypes
                    ,       booking_status = 'PENDING'::bookingstatuses
                    ,       origin_id = (
                                select  b2.booking_id
                                from    booking b2
                                where   b2.booking_id != $2
                                order by random()
                                limit   1
                            )
                    ,       is_on_change_mode = true
                    where   b.booking_id = $2
                )
                update  "order" o
                set     order_status = 'PENDING'::orderstatuses
                ,       order_state = 'HOST_APPROVAL'::orderstates
                ,       is_on_change_mode = true
                where   o.order_id = $3
                returning order_status;
                """,
            organisation_id,
            booking_id,
            order_id,
        )
        assert order_status == OrderStatusTypes.PENDING.value

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # insert `change_request_created_for_host` action cards, they must be set as expired by the trigger
        await conn.execute(
            """
            insert into event_notification(
                account_id, venue_id, space_id, organisation_id, booking_id, event_type, event_status, event_name
            )
            select  a.account_id
            ,       $1
            ,       $2
            ,       $3
            ,       $4
            ,       'ACTION'::eventtypes
            ,       'ACTIVE'::eventstatuses
            ,       'change_request_created_for_host'::eventnames
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            where   b.booking_id = $4
            """,
            venue_id,
            space_id,
            organisation_id,
            booking_id,
        )

        # cancel the paid post payment booking with refund
        new_order_status = await conn.fetchval(
            """
                with _updated_booking as (
                    update      booking b
                    set         booking_status = 'CANCELLED'::bookingstatuses
                    ,           is_deleted = true
                    ,           is_on_change_mode = false
                    where       b.booking_id = $1
                ),
                _updated_order_items as (
                    update      order_item oi
                    set         order_item_status = 'CANCELLED'::orderitemstatuses
                    where       oi.booking_id = $1
                )
                update      "order" o
                set         order_status = 'CANCELLED'::orderstatuses
                ,           order_state = 'CLOSED_BY_HOST'::orderstates
                ,           is_on_change_mode = false
                where       o.order_id = $2
                returning   o.order_status;
                """,
            booking_id,
            order_id,
        )
        assert new_order_status == OrderStatusTypes.CANCELLED.value

        notifications = await get_notifications(conn)
        assert len(notifications) == 2

        # check the notifications structure
        for notification in notifications:
            if notification.get('event_type') == EventTypes.NOTIFICATION.value:
                assert (
                    notification['event_name']
                    == EventNames.CHANGE_REQUEST_CANCELLED_BY_HOST.value
                )
            else:
                assert (
                    notification['event_name']
                    == EventNames.CHANGE_REQUEST_CREATED_FOR_HOST.value
                )
                assert (
                    notification['event_status'] == EventStatuses.EXPIRED.value
                )
                assert notification['is_deleted']

        tasks = await get_tasks(conn)
        assert len(tasks) == 1  # booker
        for task in tasks:
            assert (
                task['event_name']
                == EventNames.CHANGE_REQUEST_CANCELLED_BY_HOST.value
            )


@pytest.mark.xfail
@pytest.mark.asyncio
class TestPayoutSubmittedActionCardNotificationTrigger:
    @staticmethod
    async def _insert_space(conn, venue_id):
        await conn.execute(
            """
            insert into space(
                venue_id
            ,   booking_limit
            ,   space_url
            ,   internal_name
            )
            select  $1::int
            ,       10
            ,       'some_url'
            ,       'space name'
            returning *;
            """,
            venue_id,
        )

    async def test_payout_details_submitted_action_card(
        self, db_protocol_rollback
    ):
        conn = db_protocol_rollback.connection

        # get random venue id
        venue_id = await conn.fetchval(
            """
            select venue_id from venue order by random() limit 1;
            """
        )

        # delete all spaces
        await conn.execute(
            """
            delete from "space" s where s.venue_id = $1;
            """,
            venue_id,
        )

        # ensure the IBAN details for the organisation are not added
        await conn.execute(
            """
            delete from organisation_bank ob
            using   organisation o
            where   o.organisation_id = (select organisation_id from venue where venue_id = $1);
            """,
            venue_id,
        )

        # clean the event_notification table
        await truncate_table(conn, 'event_notification')

        # create first space for the venue
        await self._insert_space(conn, venue_id)

        await sleep(2)  # workaround to let the db trigger finish the job

        # count notification records after first space insert
        # must be 2 (space_activated + payout_details_submitted)
        notifications = await get_notifications(conn)
        assert len(notifications) == 2

        events = [record.get('event_name') for record in notifications]
        assert EventNames.PAYOUT_DETAILS_SUBMITTED.value in events

        # insert another space for the venue
        await self._insert_space(conn, venue_id)

        # check the `payout_details_submitted` notification was not created again
        notifications = await get_notifications(conn)
        events = [record.get('event_name') for record in notifications]
        payout_notification_count = Counter(events).get(
            EventNames.PAYOUT_DETAILS_SUBMITTED.value
        )
        assert payout_notification_count == 1


@pytest.mark.asyncio
@pytest.mark.skip(reason='Not implemented yet')
class TestOfferAcceptedNotification:
    """
    Test that after accepting the offer by the customer (payment) the host and the customer will
    receive dashboard notifications.
    """

    async def test_offer_accepted_notification_is_working(
        self,
        db_protocol_rollback,
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'event_notification')

        # get random pending offer
        booking_id = await conn.fetchval(
            """
            select  o.booking_id
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            where   b.booking_type = 'OFFER'::bookingtypes
            and     o.order_status = 'PENDING'::orderstatuses
            order by random()
            limit   1;
            """
        )
        assert booking_id

        # make the booking paid
        booking_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'PAID'::bookingstatuses
                where       b.booking_id = $1
                returning   b.booking_status
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'PAID'::orderitemstatuses
                where       oi.booking_id = $1
            ),
            _updated_order as (
                update      "order" o
                set         order_status = 'PAID'::orderstatuses
                where       o.booking_id = $1
            )
            select  booking_status
            from    _updated_booking;
            """,
            booking_id,
        )
        assert booking_status == BookingStatusTypes.PAID.value

        # check the event_notification table was populated by two records
        notifications = await conn.fetch(
            """
            select * from event_notification;
            """
        )
        assert notifications
        assert len(notifications) == 2
        event_names = [
            notification['event_name'] for notification in notifications
        ]
        assert event_names[0] == EventNames.OFFER_ACCEPTED.value
        assert event_names[1] == EventNames.OFFER_ACCEPTED.value

        customer_id = await conn.fetchval(
            """
            select  a.account_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    account a on a.account_id = rba.account_id
            where   o.booking_id = $1;
            """,
            booking_id,
        )
        assert customer_id

        host_id = await conn.fetchval(
            """
            select  a.account_id
            from    booking b
            join    organisation o on b.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    account a on aor.account_id = a.account_id
            where   b.booking_id = $1
            and     r.role_type = 'OWNER'::roletype;
            """,
            booking_id,
        )
        assert host_id

        notification_account_ids = [
            notification.get('account_id') for notification in notifications
        ]
        assert customer_id in notification_account_ids
        assert host_id in notification_account_ids


@pytest.mark.asyncio
class TestOrderPaidNotification:
    @staticmethod
    async def _get_booking(conn):
        booking = await conn.fetchrow(
            """
            select  b.booking_id
            ,       booker.account_id as booker_id
            ,       org.organisation_id
            ,       vendor.account_id as vendor_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    account booker on booker.account_id = rba.account_id
            join    organisation org on org.organisation_id = b.organisation_id
            join    account_organisation_role aor on aor.organisation_id = org.organisation_id
            join    account vendor on vendor.account_id = aor.account_id
            join    "role" r on aor.role_id = r.role_id
            where   b.booking_type = 'DIRECT'::bookingtypes
            and     b.booking_status = 'PENDING'::bookingstatuses
            and     b.is_afterpay_requested is false
            and     rba.relation_type = 'booker'::bookingaccountrelationtypes
            and     r.role_type = 'OWNER'::roletype
            order by random()
            limit   1;
            """
        )
        assert booking
        return booking

    @staticmethod
    async def _add_payer(conn, booking):
        payer_id = await conn.fetchval(
            """
            with _account as (
                select  a.account_id
                from    account a
                left join rel_booking_account rba on a.account_id = rba.account_id
                where   rba.account_id is null
                order by random()
                limit   1
            )
            insert into rel_booking_account(account_id, booking_id, relation_type)
            select  a.account_id
            ,       $1
            ,       'payer'::bookingaccountrelationtypes
            from    _account a
            returning account_id;
            """,
            booking['booking_id'],
        )
        assert payer_id
        return payer_id

    @staticmethod
    async def _add_team_member(conn, booking):
        team_member_id = await conn.fetchval(
            """
            with _account as (
                select  a.account_id
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                order by random()
                limit   1
            )
            insert into account_organisation_role(account_id, organisation_id, role_id)
            select  a.account_id
            ,       $1
            ,       2
            from    _account a
            returning account_id;
            """,
            booking['organisation_id'],
        )
        assert team_member_id
        return team_member_id

    @staticmethod
    def _check_notifications(  # noqa: C901
        notifications,
        test_case,
        booker_id,
        payer_id,
        vendor_id,
        team_member_id,
        organisation_id,
    ):
        if test_case in (
            'order_paid_for_booker_and_payer',
            'direct_booking_created_for_team_members_who_are_not_subscribed',
        ):
            """
            1. `booking_unpaid` action cards for the booker and payer must be set to PERFORMED
            2. New `order_paid` notifications for the booker and payer
            3. New `order_paid` notifications for the vendor and team member
            """

            assert len(notifications) == 6

            for notification in notifications:
                if (
                    notification.get('event_name')
                    == EventNames.BOOKING_UNPAID.value
                ):
                    assert notification.get('account_id') in (
                        booker_id,
                        payer_id,
                    )
                    assert not notification.get('organisation_id')
                    assert (
                        notification.get('event_status')
                        == EventStatuses.PERFORMED.value
                    )
                    assert notification.get('is_deleted')

                if notification.get(
                    'event_name'
                ) == EventNames.ORDER_PAID.value and not notification.get(
                    'organisation_id'
                ):
                    assert notification.get('account_id') in (
                        booker_id,
                        payer_id,
                    )
                    assert (
                        notification.get('event_status')
                        == EventStatuses.EXPIRED.value
                    )
                    assert (
                        notification.get('event_type')
                        == EventTypes.NOTIFICATION.value
                    )

                if notification.get(
                    'event_name'
                ) == EventNames.ORDER_PAID.value and notification.get(
                    'organisation_id'
                ):
                    assert notification.get('account_id') in (
                        vendor_id,
                        team_member_id,
                    )
                    assert (
                        notification.get('organisation_id') == organisation_id
                    )
                    assert (
                        notification.get('event_status')
                        == EventStatuses.EXPIRED.value
                    )
                    assert (
                        notification.get('event_type')
                        == EventTypes.NOTIFICATION.value
                    )
        elif test_case == 'post_payment_booking_paid':
            """
            1. `booking_unpaid` action cards for the vendor and team member must be set to PERFORMED
            2. New `order_paid` notifications for the vendor and team member
            """

            assert len(notifications) == 4

            for notification in notifications:
                if (
                    notification.get('event_name')
                    == EventNames.BOOKING_UNPAID.value
                ):
                    assert notification.get('account_id') in (
                        vendor_id,
                        team_member_id,
                    )
                    assert (
                        notification.get('event_status')
                        == EventStatuses.PERFORMED.value
                    )
                    assert notification.get('is_deleted')
                    assert (
                        notification.get('organisation_id') == organisation_id
                    )
                elif (
                    notification.get('event_name')
                    == EventNames.ORDER_PAID.value
                ):
                    assert notification.get('account_id') in (
                        vendor_id,
                        team_member_id,
                    )
                    assert (
                        notification.get('event_status')
                        == EventStatuses.EXPIRED.value
                    )
                    assert (
                        notification.get('event_type')
                        == EventTypes.NOTIFICATION.value
                    )
                    assert (
                        notification.get('organisation_id') == organisation_id
                    )
        elif test_case == 'prospect_booking_approved':
            """
            1. `booking_unpaid` action cards for the booker and payer must be set to PERFORMED
            """

            assert len(notifications) == 2

            for notification in notifications:
                if (
                    notification.get('event_name')
                    == EventNames.BOOKING_UNPAID.value
                ):
                    assert notification.get('account_id') in (
                        booker_id,
                        payer_id,
                    )
                    assert not notification.get('organisation_id')
                    assert (
                        notification.get('event_status')
                        == EventStatuses.PERFORMED.value
                    )
                    assert notification.get('is_deleted')
        elif test_case == 'post_payment_booking_paid':
            """
            1. `booking_unpaid` action cards for the vendor and team member must be set to PERFORMED
            2. New `order_paid` notifications for the vendor and team member
            """

            assert len(notifications) == 4

            for notification in notifications:
                if (
                    notification.get('event_name')
                    == EventNames.BOOKING_UNPAID.value
                ):
                    assert notification.get('account_id') in (
                        vendor_id,
                        team_member_id,
                    )
                    assert (
                        notification.get('event_status')
                        == EventStatuses.PERFORMED.value
                    )
                    assert notification.get('is_deleted')
                    assert (
                        notification.get('organisation_id') == organisation_id
                    )
                elif (
                    notification.get('event_name')
                    == EventNames.ORDER_PAID.value
                ):
                    assert notification.get('account_id') in (
                        vendor_id,
                        team_member_id,
                    )
                    assert (
                        notification.get('event_status')
                        == EventStatuses.EXPIRED.value
                    )
                    assert (
                        notification.get('event_type')
                        == EventTypes.NOTIFICATION.value
                    )
                    assert (
                        notification.get('organisation_id') == organisation_id
                    )
        elif test_case == 'post_payment_booking_paid':
            """
            1. `booking_unpaid` action cards for the vendor and team member must be set to PERFORMED
            2. New `order_paid` notifications for the vendor and team member
            """

            assert len(notifications) == 4

            for notification in notifications:
                if (
                    notification.get('event_name')
                    == EventNames.BOOKING_UNPAID.value
                ):
                    assert notification.get('account_id') in (
                        vendor_id,
                        team_member_id,
                    )
                    assert (
                        notification.get('event_status')
                        == EventStatuses.PERFORMED.value
                    )
                    assert notification.get('is_deleted')
                    assert (
                        notification.get('organisation_id') == organisation_id
                    )
        elif (
            test_case
            == 'order_paid_for_booker_and_payer_who_are_not_subscribed'
        ):
            """
            1. `booking_unpaid` action cards for the booker and payer must be set to PERFORMED
            2. No `order_paid` notifications for the booker and payer
            3. New `order_paid` notifications for the vendor and team member
            """

            assert len(notifications) == 4

            for notification in notifications:
                if (
                    notification.get('event_name')
                    == EventNames.BOOKING_UNPAID.value
                ):
                    assert notification.get('account_id') in (
                        booker_id,
                        payer_id,
                    )
                    assert not notification.get('organisation_id')
                    assert (
                        notification.get('event_status')
                        == EventStatuses.PERFORMED.value
                    )
                    assert notification.get('is_deleted')

                if (
                    notification.get('event_name')
                    == EventNames.ORDER_PAID.value
                ):
                    assert notification.get('account_id') in (
                        vendor_id,
                        team_member_id,
                    )
                    assert (
                        notification.get('organisation_id') == organisation_id
                    )
                    assert (
                        notification.get('event_status')
                        == EventStatuses.EXPIRED.value
                    )
                    assert (
                        notification.get('event_type')
                        == EventTypes.NOTIFICATION.value
                    )

    @staticmethod
    def _check_tasks(tasks, test_case):
        if test_case == 'order_paid_for_booker_and_payer':
            """
            1. New `order_paid` emails for the booker, payer and team members
            2. New `direct_booking_created` emails for the vendor and team member
            """

            assert len(tasks) == 6

            for task in tasks:
                assert task.get('event_name') in [
                    EventNames.ORDER_PAID.value,
                    EventNames.DIRECT_BOOKING_CREATED.value,
                ]

                if task['event_name'] == EventNames.ORDER_PAID.value:
                    assert task['payload'].get('calendar')
        elif (
            test_case
            == 'order_paid_for_booker_and_payer_who_are_not_subscribed'
        ):
            """
            1. New `direct_booking_created` emails only for the vendor and team member
            2. New `order_paid` emails for team members
            """

            assert len(tasks) == 4

            for task in tasks:
                assert task.get('event_name') in [
                    EventNames.ORDER_PAID.value,
                    EventNames.DIRECT_BOOKING_CREATED.value,
                ]
        elif (
            test_case
            == 'direct_booking_created_for_team_members_who_are_not_subscribed'
        ):
            """
            1. New `order_paid` emails for the booker, payer and team members
            """

            assert len(tasks) == 4

            for task in tasks:
                assert task.get('event_name') == EventNames.ORDER_PAID.value
        elif test_case == 'post_payment_booking_paid':
            assert not tasks
        elif test_case == 'prospect_booking_approved':
            """
            1. New `order_paid` emails for the booker, payer and team members
            """

            assert len(tasks) == 4

            for task in tasks:
                assert task.get('event_name') == EventNames.ORDER_PAID.value

    @pytest.mark.parametrize(
        'test_case',
        [
            'order_paid_for_booker_and_payer',
            'order_paid_for_booker_and_payer_who_are_not_subscribed',
            'direct_booking_created_for_team_members_who_are_not_subscribed',
            'post_payment_booking_paid',
            'prospect_booking_approved',
        ],
    )
    async def test_order_paid_notifications(  # noqa: C901
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        booking = await self._get_booking(conn)
        booking_id = booking['booking_id']
        booker_id = booking['booker_id']
        vendor_id = booking['vendor_id']
        organisation_id = booking['organisation_id']

        payer_id = await self._add_payer(conn, booking)
        team_member_id = await self._add_team_member(conn, booking)

        # clear team membership notifications
        await conn.execute(
            """
            delete from event_notification where event_name = 'team_membership_invitation';
            """
        )

        if (
            test_case
            == 'order_paid_for_booker_and_payer_who_are_not_subscribed'
        ):
            await disable_notification(conn, booker_id, 'order_paid')
            await disable_notification(conn, payer_id, 'order_paid')
        elif (
            test_case
            == 'direct_booking_created_for_team_members_who_are_not_subscribed'
        ):
            await disable_notification(
                conn, vendor_id, 'direct_booking_created'
            )
            await disable_notification(
                conn, team_member_id, 'direct_booking_created'
            )
        elif test_case == 'post_payment_booking_paid':
            await conn.execute(
                """
                update  booking b
                set     is_afterpay_requested = true
                ,       booking_type = 'REQUEST'::bookingtypes
                where   b.booking_id = $1;
                """,
                booking_id,
            )
        elif test_case == 'prospect_booking_approved':
            await make_prospect_booking(conn, booking_id)

        if test_case != 'post_payment_booking_paid':
            # insert `booking_unpaid` notifications for booker and payer
            # (these actions must be set to performed after test)
            await conn.execute(
                """
                insert into event_notification(
                    account_id, venue_id, space_id, booking_id, event_name, event_type, event_status
                )
                values (
                    $1
                ,   (select s.venue_id from "space" s join booking b on s.space_id = b.space_id where b.booking_id = $2)
                ,   (select space_id from booking where booking_id = $2)
                ,   $2
                ,   'booking_unpaid'::eventnames
                ,   'ACTION'::eventtypes
                ,   'ACTIVE'::eventstatuses
                ),
                (
                    $3
                ,   (select s.venue_id from "space" s join booking b on s.space_id = b.space_id where b.booking_id = $2)
                ,   (select space_id from booking where booking_id = $2)
                ,   $2
                ,   'booking_unpaid'::eventnames
                ,   'ACTION'::eventtypes
                ,   'ACTIVE'::eventstatuses
                )
                on conflict do nothing;
                """,
                booker_id,
                booking_id,
                payer_id,
            )
        else:
            # insert `booking_unpaid` notifications for vendor and team member
            # (these actions must be set to performed after test)
            await conn.execute(
                """
                insert into event_notification(
                    account_id, venue_id, space_id, booking_id, organisation_id, event_name, event_type, event_status
                )
                values (
                    $1
                ,   (select s.venue_id from "space" s join booking b on s.space_id = b.space_id where b.booking_id = $2)
                ,   (select space_id from booking where booking_id = $2)
                ,   $2
                ,   $3
                ,   'booking_unpaid'::eventnames
                ,   'ACTION'::eventtypes
                ,   'ACTIVE'::eventstatuses
                ),
                (
                    $4
                ,   (select s.venue_id from "space" s join booking b on s.space_id = b.space_id where b.booking_id = $2)
                ,   (select space_id from booking where booking_id = $2)
                ,   $2
                ,   $3
                ,   'booking_unpaid'::eventnames
                ,   'ACTION'::eventtypes
                ,   'ACTIVE'::eventstatuses
                )
                on conflict do nothing;
                """,
                vendor_id,
                booking_id,
                organisation_id,
                team_member_id,
            )

        # make the booking paid
        order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'PAID'::bookingstatuses
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'PAID'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'PAID'::orderstatuses
            ,           order_state = 'PAID'::orderstates
            where       o.booking_id = $1
            returning   o.order_status;
            """,
            booking_id,
        )
        assert order_status == OrderStatusTypes.PAID.value

        notifications = await get_notifications(conn)
        self._check_notifications(
            notifications,
            test_case,
            booker_id,
            payer_id,
            vendor_id,
            team_member_id,
            organisation_id,
        )

        tasks = await get_tasks(conn)
        self._check_tasks(tasks, test_case)

        if test_case == 'order_paid_for_booker_and_payer':
            # run the trigger again to check it works only one time
            await conn.execute(
                """
                with _updated_booking as (
                    update      booking b
                    set         booking_status = 'PAID'::bookingstatuses
                    where       b.booking_id = $1
                ),
                _updated_order_items as (
                    update      order_item oi
                    set         order_item_status = 'PAID'::orderitemstatuses
                    where       oi.booking_id = $1
                )
                update      "order" o
                set         order_status = 'PAID'::orderstatuses
                ,           order_state = 'PAID'::orderstates
                where       o.booking_id = $1
                returning   o.order_status;
                """,
                booking_id,
            )
            notifications = await get_notifications(conn)
            self._check_notifications(
                notifications,
                test_case,
                booker_id,
                payer_id,
                vendor_id,
                team_member_id,
                organisation_id,
            )
            tasks = await get_tasks(conn)
            self._check_tasks(tasks, test_case)


@pytest.mark.asyncio
class TestBookingRequestDeclinedNotification:
    @staticmethod
    def _check_notifications(
        notifications, booker_id, vendor_id, test_case, booking_id, origin_id
    ):
        """
        1. `booking_request_created_for_host` action card must be performed
        2. New `booking_request_declined` notification for the vendor
        3. New `booking_request_declined` notification for the booker
        4. Different event names if the booking is a change request
        """

        assert (
            len(notifications) == 3
            if test_case != 'booker_has_disabled_notification'
            else 2
        )

        action_card_event_name = (
            EventNames.BOOKING_REQUEST_CREATED_FOR_HOST.value
        )
        notification_event_name = EventNames.BOOKING_REQUEST_DECLINED.value

        if test_case == 'change_request_declined':
            action_card_event_name = (
                EventNames.CHANGE_REQUEST_CREATED_FOR_HOST.value
            )
            notification_event_name = EventNames.CHANGE_REQUEST_DECLINED.value

        for notification in notifications:
            if notification.get('event_name') == action_card_event_name:
                assert notification.get('event_status') == (
                    EventStatuses.EXPIRED.value
                    if test_case
                    not in [
                        'prospect_booking_declined',
                        'booker_has_disabled_notification',
                        'booker_has_no_disabled_notifications',
                    ]
                    else EventStatuses.PERFORMED.value
                )
                assert notification.get('is_deleted')
            elif notification.get('event_name') == notification_event_name:
                assert (
                    notification.get('event_type')
                    == EventTypes.NOTIFICATION.value
                )
                assert (
                    notification.get('event_status')
                    == EventStatuses.EXPIRED.value
                )
                assert not notification.get('is_read')
                recipient_ids = [booker_id, vendor_id]
                if test_case == 'booker_has_disabled_notification':
                    recipient_ids.remove(booker_id)
                assert notification.get('account_id') in recipient_ids
                if test_case == 'change_request_declined':
                    assert notification.get('booking_id') == origin_id
                    assert not notification.get('is_deleted')
                else:
                    assert notification.get('booking_id') == booking_id
                    assert not notification.get('is_deleted')

    @staticmethod
    def _check_tasks(tasks, test_case):
        if test_case == 'booker_has_no_disabled_notifications':
            """
            Only new email `booking_request_declined` for the booker
            """

            assert len(tasks) == 1
            assert (
                tasks[0]['event_name']
                == EventNames.BOOKING_REQUEST_DECLINED.value
            )
        elif test_case == 'change_request_declined':
            """
            Only new email `change_request_declined` for the booker
            """

            assert len(tasks) == 1
            assert (
                tasks[0]['event_name']
                == EventNames.CHANGE_REQUEST_DECLINED.value
            )
        elif test_case == 'prospect_booking_declined':
            """
            1. New email `booking_request_declined` for the booker
            2. New email `prospect_request_unsubscribed_for_host` for the vendor
            """

            assert len(tasks) == 2
            for task in tasks:
                assert task.get('event_name') in [
                    EventNames.BOOKING_REQUEST_DECLINED.value,
                    EventNames.PROSPECT_REQUEST_UNSUBSCRIBED_FOR_HOST.value,
                ]
        else:
            assert not tasks

    @pytest.mark.parametrize(
        'test_case',
        [
            'booker_has_no_disabled_notifications',
            'booker_has_disabled_notification',
            'prospect_booking_declined',
            'change_request_declined',
        ],
    )
    async def test_booking_request_declined_notification(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # get random booking (REQUEST, PENDING)
        booking = await conn.fetchrow(
            """
            select  b.booking_id
            ,       vendor.account_id as vendor_id
            ,       booker.account_id as booker_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    organisation org on org.organisation_id = b.organisation_id
            join    account_organisation_role aor on aor.organisation_id = org.organisation_id
            join    account vendor on vendor.account_id = aor.account_id
            join    "role" r on aor.role_id = r.role_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    account booker on booker.account_id = rba.account_id
            where   b.booking_type = 'REQUEST'::bookingtypes
            and     b.booking_status = 'PENDING'::bookingstatuses
            and     r.role_type = 'OWNER'::roletype
            and     rba.relation_type = 'booker'::bookingaccountrelationtypes
            order by random()
            limit   1;
            """
        )
        assert booking
        booking_id = booking['booking_id']
        vendor_id = booking['vendor_id']
        booker_id = booking['booker_id']
        origin_id = None

        if test_case == 'booker_has_disabled_notification':
            await disable_notification(
                conn, booker_id, 'booking_request_declined'
            )
        elif test_case == 'prospect_booking_declined':
            await conn.execute(
                """
                update  booking b
                set     booking_meta = '{"is_opted_out": true}'::jsonb
                where   b.booking_id = $1;
                """,
                booking_id,
            )
        elif test_case == 'change_request_declined':
            origin_id = await conn.fetchval(
                """
                update  booking b
                set     origin_id = (
                            select  b2.booking_id
                            from    booking b2
                            where   b2.booking_id != $1
                            order by random()
                            limit   1
                        )
                ,       is_on_change_mode = true
                where   b.booking_id = $1
                returning b.origin_id;
                """,
                booking_id,
            )

        if test_case == 'change_request_declined':
            action_card_event_name = (
                EventNames.CHANGE_REQUEST_CREATED_FOR_HOST.value
            )
        else:
            action_card_event_name = (
                EventNames.BOOKING_REQUEST_CREATED_FOR_HOST.value
            )

        # insert action for vendor which must be set to performed after test
        await conn.execute(
            """
            insert into event_notification(
                account_id, venue_id, space_id, booking_id, organisation_id, event_name, event_type, event_status
            )
            values (
                $1
            ,   (select s.venue_id from "space" s join booking b on s.space_id = b.space_id where b.booking_id = $2)
            ,   (select space_id from booking where booking_id = $2)
            ,   $2
            ,   (select organisation_id from booking where booking_id = $2)
            ,   $3::eventnames
            ,   'ACTION'::eventtypes
            ,   'ACTIVE'::eventstatuses
            )
            on conflict do nothing;
            """,
            vendor_id,
            booking_id,
            action_card_event_name,
        )

        # make the booking declined
        order_status = await conn.fetchval(
            """
            with _updated_booking as (
                update      booking b
                set         booking_status = 'DECLINED'::bookingstatuses
                ,           is_deleted = $2::boolean
                where       b.booking_id = $1
            ),
            _updated_order_items as (
                update      order_item oi
                set         order_item_status = 'DECLINED'::orderitemstatuses
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'DECLINED'::orderstatuses
            ,           order_state = 'HOST_APPROVAL'::orderstates
            where       o.booking_id = $1
            returning   o.order_status;
            """,
            booking_id,
            test_case == 'change_request_declined',
        )
        assert order_status == OrderStatusTypes.DECLINED.value

        notifications = await get_notifications(conn)
        self._check_notifications(
            notifications,
            booker_id,
            vendor_id,
            test_case,
            booking_id,
            origin_id,
        )

        tasks = await get_tasks(conn)
        self._check_tasks(tasks, test_case)


@pytest.mark.asyncio
class TestDirectBookingExpiredNotification:
    @pytest.mark.parametrize(
        'test_case',
        [
            'booker_has_no_disabled_notifications',
            'booker_has_notification_disabled',
        ],
    )
    async def test_direct_booking_expired_notification(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # get random pending direct booking
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    account as vendor on aor.account_id = vendor.account_id
            join    account as booker on rba.account_id = booker.account_id
            where   b.booking_type = 'DIRECT'::bookingtypes
            and     b.booking_status = 'PENDING'::bookingstatuses
            and     rba.relation_type = 'booker'::bookingaccountrelationtypes
            and     r.role_type = 'OWNER'
            order by random()
            limit   1;
            """
        )
        assert booking_id

        # remove all other bookings
        await conn.execute(
            """
            delete from booking
            where booking_id != $1;
            """,
            booking_id,
        )

        # define the vendor ID and the booker ID
        participants = await conn.fetchrow(
            """
            select  vendor.account_id as vendor_id, booker.account_id as booker_id
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    account as booker on rba.account_id = booker.account_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    account as vendor on vendor.account_id = aor.account_id
            where   b.booking_id = $1 and r.role_type = 'OWNER'::roletype;
            """,
            booking_id,
        )
        assert participants
        vendor_id = participants['vendor_id']
        booker_id = participants['booker_id']
        assert vendor_id
        assert booker_id

        if test_case == 'booker_has_notification_disabled':
            await disable_notification(conn, booker_id, 'booking_expired')

        # insert `booking_unpaid` notification for booker (this event must be set to performed after test)
        await conn.execute(
            """
            insert into event_notification(
                account_id, venue_id, space_id, booking_id, organisation_id, event_name, event_type, event_status
            )
            values (
                $1
            ,   (select s.venue_id from "space" s join booking b on s.space_id = b.space_id where b.booking_id = $2)
            ,   (select space_id from booking where booking_id = $2)
            ,   $2
            ,   (select organisation_id from booking where booking_id = $2)
            ,   'booking_unpaid'::eventnames
            ,   'NOTIFICATION'::eventtypes
            ,   'ACTIVE'::eventstatuses
            );
            """,
            booker_id,
            booking_id,
        )

        # set the reservation deadline to the past
        await conn.execute(
            """
            update      booking b
            set         ts_reservation_end = now() - interval '1 day'
            where       b.booking_id = $1;
            """,
            booking_id,
        )

        # trigger the cron job manually
        await conn.execute(
            """
            select * from booking_check_for_reservation_dl();
            """
        )

        # booking, order and order items must have been set expired by the cron job
        status = await conn.fetchrow(
            """
            select  b.booking_status, o.order_status, o.order_state, oi.order_item_status
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            where   b.booking_id = $1
            limit   1;
            """,
            booking_id,
        )
        assert status
        assert status.get('booking_status') == BookingStatusTypes.EXPIRED.value
        assert status.get('order_status') == OrderStatusTypes.EXPIRED.value
        assert status.get('order_state') == OrderStateTypes.EXPIRED.value
        assert (
            status.get('order_item_status') == OrderItemStatuses.EXPIRED.value
        )

        # check the event_notification table is populated by two records
        # one for vendor and one for booker
        notifications = await get_notifications(conn)
        assert notifications
        assert (
            len(notifications) == 3
            if test_case != 'booker_has_notification_disabled'
            else 2
        )

        # check the booking unpaid notification is set to expired for booker
        unpaid_notification = None
        for notification in notifications:
            if (
                notification.get('event_name')
                == EventNames.BOOKING_UNPAID.value
            ):
                unpaid_notification = notification
                notifications.remove(unpaid_notification)
        assert unpaid_notification.get('event_status') == 'EXPIRED'
        assert unpaid_notification.get('is_deleted')

        # check the notifications are created for the correct users
        notification_account_ids = [
            notification['account_id'] for notification in notifications
        ]
        recipient_ids = [vendor_id, booker_id]
        if test_case == 'booker_has_notification_disabled':
            recipient_ids.remove(booker_id)
        assert sorted(notification_account_ids) == sorted(recipient_ids)

        # check the notifications structure
        for notification in notifications:
            assert (
                notification['event_name'] == EventNames.BOOKING_EXPIRED.value
            )
            assert notification['account_id'] in recipient_ids
            assert notification['event_type'] == EventTypes.NOTIFICATION.value

            # for the booker the notification must be created without organisation_id
            if notification['account_id'] == booker_id:
                assert notification['organisation_id'] is None

        # check the email task is created only for the booker
        tasks = await get_tasks(conn)

        if test_case == 'booker_has_no_disabled_notifications':
            assert tasks
            assert len(tasks) == 1
            assert tasks[0]['event_name'] == EventNames.BOOKING_EXPIRED.value
        else:
            assert not tasks


@pytest.mark.asyncio
class TestBookingRequestExpiredNotification:
    @staticmethod
    def _check_notifications(notifications, booker_id, vendor_id, test_case):
        """
        1. `booking_request_created_for_host` notification for the vendor must be deleted
        2. New `booking_request_expired_for_host` notification must be added for the vendor
        3. New `booking_request_expired_for_customer` notification must be added for the booker
        """

        assert (
            len(notifications) == 3
            if test_case != 'booker_has_notifications_disabled'
            else 2
        )

        for notification in notifications:
            if (
                notification.get('event_name')
                == EventNames.BOOKING_REQUEST_CREATED_FOR_HOST.value
            ):
                assert notification.get('is_deleted')
            elif (
                notification.get('event_name')
                == EventNames.BOOKING_REQUEST_EXPIRED_FOR_HOST.value
            ):
                assert (
                    notification.get('event_type')
                    == EventTypes.NOTIFICATION.value
                )
                assert (
                    notification.get('event_status')
                    == EventStatuses.EXPIRED.value
                )
                assert not notification.get('is_deleted')
                assert not notification.get('is_read')
                assert notification.get('organisation_id')
                assert notification.get('account_id') == vendor_id
            elif (
                notification.get('event_name')
                == EventNames.BOOKING_REQUEST_EXPIRED_FOR_CUSTOMER.value
            ):
                assert (
                    notification.get('event_type')
                    == EventTypes.NOTIFICATION.value
                )
                assert (
                    notification.get('event_status')
                    == EventStatuses.EXPIRED.value
                )
                assert not notification.get('is_deleted')
                assert not notification.get('is_read')
                assert not notification.get('organisation_id')
                assert notification.get('account_id') == booker_id

    @staticmethod
    def _check_tasks(tasks, test_case):
        if test_case == 'booker_has_no_disabled_notifications':
            """
            1. New email `booking_request_expired_for_customer` is added for the booker
            2. New email `booking_request_expired_for_host` is added for the vendor
            """

            assert len(tasks) == 2
            for task in tasks:
                assert task.get('event_name') in [
                    EventNames.BOOKING_REQUEST_EXPIRED_FOR_CUSTOMER.value,
                    EventNames.BOOKING_REQUEST_EXPIRED_FOR_HOST.value,
                ]
        elif test_case == 'booking_is_prospect':
            """
            1. New email `booking_request_expired_for_customer` is added for the booker
            2. New email `prospect_request_unsubscribed_for_host` is added for the vendor
            """

            assert len(tasks) == 2
            for task in tasks:
                assert task.get('event_name') in [
                    EventNames.BOOKING_REQUEST_EXPIRED_FOR_CUSTOMER.value,
                    EventNames.PROSPECT_REQUEST_UNSUBSCRIBED_FOR_HOST.value,
                ]
        else:
            """
            New email `booking_request_expired_for_host` is added only for the vendor
            """

            assert len(tasks) == 1
            assert (
                tasks[0].get('event_name')
                == EventNames.BOOKING_REQUEST_EXPIRED_FOR_HOST.value
            )

    @pytest.mark.parametrize(
        'test_case',
        [
            'booker_has_no_disabled_notifications',
            'booker_has_notifications_disabled',
            'booking_is_prospect',
        ],
    )
    async def test_booking_request_expired_notification(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        # get random pending booking request
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    organisation_reliability_rating orr on org.organisation_id = orr.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    role r on aor.role_id = r.role_id
            join    account a on aor.account_id = a.account_id
            where   b.booking_type = 'REQUEST'::bookingtypes
            and     o.order_status = 'PENDING'::orderstatuses
            and     o.order_state = 'HOST_APPROVAL'::orderstates
            and     r.role_type = 'OWNER'
            and     orr.score > 4
            order by random()
            limit   1;
            """
        )
        assert booking_id

        await conn.execute(
            """
            update "order" o
            set order_state = 'HOST_APPROVAL'::orderstates
            where o.booking_id = $1;
            """,
            booking_id,
        )

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')
        await conn.execute(
            """
            delete from booking where booking_id != $1;
            """,
            booking_id,
        )

        # define the vendor ID and the booker ID
        participants = await conn.fetchrow(
            """
            select  vendor.account_id as vendor_id, booker.account_id as booker_id
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    account as booker on rba.account_id = booker.account_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    account as vendor on vendor.account_id = aor.account_id
            where   b.booking_id = $1 and r.role_type = 'OWNER'::roletype;
            """,
            booking_id,
        )
        assert participants
        vendor_id = participants['vendor_id']
        booker_id = participants['booker_id']
        assert vendor_id
        assert booker_id

        if test_case == 'booker_has_notifications_disabled':
            await disable_notification(
                conn, booker_id, 'booking_request_expired_for_customer'
            )

        # insert `booking_request_created_for_host` notification for vendor
        # (this event must be set to expired after test)
        await conn.execute(
            """
            insert into event_notification(
                account_id, venue_id, space_id, booking_id, organisation_id, event_name, event_type, event_status
            )
            values (
                $1
            ,   (select s.venue_id from "space" s join booking b on s.space_id = b.space_id where b.booking_id = $2)
            ,   (select space_id from booking where booking_id = $2)
            ,   $2
            ,   (select organisation_id from booking where booking_id = $2)
            ,   'booking_request_created_for_host'::eventnames
            ,   'NOTIFICATION'::eventtypes
            ,   'ACTIVE'::eventstatuses
            );
            """,
            vendor_id,
            booking_id,
        )

        if test_case == 'booking_is_prospect':
            await make_prospect_booking(conn, booking_id)

        # set the reservation deadline to the past
        await conn.execute(
            """
            update      booking b
            set         ts_reservation_end = now() - interval '1 week'
            where       b.booking_id = $1;
            """,
            booking_id,
        )

        # trigger the cron job manually
        await conn.execute(
            """
            select * from booking_check_for_reservation_dl();
            """
        )

        # booking, order and order items must have been set expired by the cron job
        status = await conn.fetchrow(
            """
            select  b.booking_status, o.order_status, o.order_state, oi.order_item_status
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            where   b.booking_id = $1
            limit   1;
            """,
            booking_id,
        )
        assert status
        assert status.get('booking_status') == BookingStatusTypes.EXPIRED.value
        assert status.get('order_status') == OrderStatusTypes.EXPIRED.value
        assert status.get('order_state') == OrderStateTypes.EXPIRED.value
        assert (
            status.get('order_item_status') == OrderItemStatuses.EXPIRED.value
        )

        notifications = await get_notifications(conn)
        self._check_notifications(
            notifications, booker_id, vendor_id, test_case
        )

        tasks = await get_tasks(conn)
        self._check_tasks(tasks, test_case)


@pytest.mark.asyncio
class TestBookingRequestApprovalDeadlineExpiredNotification:
    @staticmethod
    def _check_notifications(
        notifications, booker_id, vendor_id, booking_id, test_case
    ):
        expected_notifications = 3
        if test_case in (
            'booking_request_approval_deadline_is_not_expired',
            'booking_request_approval_deadline_expires_with_invalid_status',
        ):
            expected_notifications = 1

        assert len(notifications) == expected_notifications

        for notification in notifications:
            if test_case == 'booking_request_approval_deadline_expires':
                if notification.get('event_type') == EventTypes.ACTION.value:
                    assert (
                        notification.get('event_status')
                        == EventStatuses.EXPIRED.value
                    )
                    assert notification.get('is_deleted')
                    assert notification.get('account_id') == vendor_id
                    assert (
                        notification.get('event_name')
                        == EventNames.BOOKING_REQUEST_CREATED_FOR_HOST.value
                    )
                else:
                    assert (
                        notification.get('event_status')
                        == EventStatuses.EXPIRED.value
                    )
                    assert notification.get('event_name') in (
                        EventNames.BOOKING_REQUEST_EXPIRED_FOR_CUSTOMER.value,
                        EventNames.BOOKING_REQUEST_EXPIRED_FOR_HOST.value,
                    )
                    assert notification.get('account_id') in [
                        vendor_id,
                        booker_id,
                    ]
                assert notification.get('booking_id') == booking_id
            elif test_case == 'change_request_approval_deadline_expires':
                if notification.get('event_type') == EventTypes.ACTION.value:
                    assert (
                        notification.get('event_status')
                        == EventStatuses.EXPIRED.value
                    )
                    assert notification.get('is_deleted')
                    assert notification.get('account_id') == vendor_id
                    assert (
                        notification.get('event_name')
                        == EventNames.CHANGE_REQUEST_CREATED_FOR_HOST.value
                    )
                    assert notification.get('booking_id') == booking_id
                else:
                    assert (
                        notification.get('event_status')
                        == EventStatuses.EXPIRED.value
                    )
                    assert notification.get('event_name') in (
                        EventNames.CHANGE_REQUEST_EXPIRED_FOR_CUSTOMER.value,
                        EventNames.CHANGE_REQUEST_EXPIRED_FOR_HOST.value,
                    )
                    assert notification.get('account_id') in [
                        vendor_id,
                        booker_id,
                    ]
                    assert notification.get('booking_id') is not None
                    assert notification.get('booking_id') != booking_id
            else:
                assert (
                    notification.get('event_status')
                    == EventStatuses.ACTIVE.value
                )
                assert not notification.get('is_deleted')
                assert notification.get('account_id') == vendor_id
                assert (
                    notification.get('event_name')
                    == EventNames.BOOKING_REQUEST_CREATED_FOR_HOST.value
                )

    @staticmethod
    def _check_tasks(tasks, test_case):
        expected_tasks = 2

        if test_case in (
            'booking_request_approval_deadline_is_not_expired',
            'booking_request_approval_deadline_expires_with_invalid_status',
        ):
            expected_tasks = 0

        assert len(tasks) == expected_tasks

        for task in tasks:
            if test_case != 'change_request_approval_deadline_expires':
                assert task.get('event_name') in (
                    EventNames.BOOKING_REQUEST_EXPIRED_FOR_HOST.value,
                    EventNames.BOOKING_REQUEST_EXPIRED_FOR_CUSTOMER.value,
                )
            else:
                assert task.get("event_name") in (
                    EventNames.CHANGE_REQUEST_EXPIRED_FOR_CUSTOMER.value,
                    EventNames.CHANGE_REQUEST_EXPIRED_FOR_HOST.value,
                )

    @pytest.mark.parametrize(
        'test_case',
        [
            'booking_request_approval_deadline_expires',
            'booking_request_approval_deadline_is_not_expired',
            'booking_request_approval_deadline_expires_with_invalid_status',
            'change_request_approval_deadline_expires',
        ],
    )
    async def test_booking_request_approval_deadline_expired_notification(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        # get random pending booking request
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    organisation_reliability_rating orr on org.organisation_id = orr.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    role r on aor.role_id = r.role_id
            join    account a on aor.account_id = a.account_id
            where   b.booking_type = 'REQUEST'::bookingtypes
            and     o.order_status = 'PENDING'::orderstatuses
            and     o.order_state = 'HOST_APPROVAL'::orderstates
            and     r.role_type = 'OWNER'
            and     orr.score > 4
            and     o.ts_host_approval_dl > now()
            order by random()
            limit   1;
            """
        )
        assert booking_id

        origin_booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            where   b.booking_status = 'PAID'::bookingstatuses
            and     b.booking_id != $1
            order by random()
            limit   1;
            """,
            booking_id,
        )
        assert origin_booking_id

        await conn.execute(
            """
            update  "order" o
            set     order_state = 'HOST_APPROVAL'::orderstates
            ,       order_status = case when $2 then 'PAID'::orderstatuses else o.order_status end
            ,       is_on_change_mode = $3
            where   o.booking_id = $1;
            """,
            booking_id,
            test_case
            == 'booking_request_approval_deadline_expires_with_invalid_status',
            test_case == 'change_request_approval_deadline_expires',
        )

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')
        await conn.execute(
            """
            delete from booking where booking_id not in ($1, $2);
            """,
            booking_id,
            origin_booking_id,
        )

        # define the vendor ID and the booker ID
        participants = await conn.fetchrow(
            """
            select  vendor.account_id as vendor_id, booker.account_id as booker_id
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    account as booker on rba.account_id = booker.account_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    account as vendor on vendor.account_id = aor.account_id
            where   b.booking_id = $1 and r.role_type = 'OWNER'::roletype;
            """,
            booking_id,
        )
        assert participants
        vendor_id = participants['vendor_id']
        booker_id = participants['booker_id']
        assert vendor_id
        assert booker_id

        if test_case == 'booker_has_notifications_disabled':
            await disable_notification(
                conn, booker_id, 'booking_request_expired_for_customer'
            )
        if test_case != 'change_request_approval_deadline_expires':
            # insert `booking_request_created_for_host` action card for vendor
            # (this event must be set to expired after test)
            await conn.execute(
                """
                insert into event_notification(
                    account_id, venue_id, space_id, booking_id, organisation_id, event_name, event_type, event_status
                )
                values (
                    $1
                ,   (select s.venue_id from "space" s join booking b on s.space_id = b.space_id where b.booking_id = $2)
                ,   (select space_id from booking where booking_id = $2)
                ,   $2
                ,   (select organisation_id from booking where booking_id = $2)
                ,   'booking_request_created_for_host'::eventnames
                ,   'ACTION'::eventtypes
                ,   'ACTIVE'::eventstatuses
                );
                """,
                vendor_id,
                booking_id,
            )
        else:
            # insert `change_request_created_for_host` action card for vendor
            # (this event must be set to expired after test)
            await conn.execute(
                """
                insert into event_notification(
                    account_id, venue_id, space_id, booking_id, organisation_id, event_name, event_type, event_status
                )
                values (
                    $1
                ,   (select s.venue_id from "space" s join booking b on s.space_id = b.space_id where b.booking_id = $2)
                ,   (select space_id from booking where booking_id = $2)
                ,   $2
                ,   (select organisation_id from booking where booking_id = $2)
                ,   'change_request_created_for_host'::eventnames
                ,   'ACTION'::eventtypes
                ,   'ACTIVE'::eventstatuses
                );
                """,
                vendor_id,
                booking_id,
            )

            await conn.execute(
                """
                update  booking b
                set     origin_id = (
                            select  b2.booking_id
                            from    booking b2
                            where   b2.booking_id != b.booking_id
                            order by random()
                            limit   1
                        )
                ,       is_on_change_mode = true
                where   b.booking_id = $1;
                """,
                booking_id,
            )

        if test_case != 'booking_request_approval_deadline_is_not_expired':
            # set the host approval deadline to the past
            await conn.execute(
                """
                update      "order" o
                set         ts_host_approval_dl = now() - interval '1 day'
                where       o.booking_id = $1;
                """,
                booking_id,
            )

        # trigger the cron job manually
        await conn.execute(
            """
            select * from order_check_for_host_approval_dl();
            """
        )

        expired_booking = await conn.fetchrow(
            """
            select  b.is_deleted
            from    booking b
            where   b.booking_id = $1;
            """,
            booking_id,
        )
        assert expired_booking['is_deleted'] == (
            test_case == 'change_request_approval_deadline_expires'
        )

        notifications = await get_notifications(conn)
        self._check_notifications(
            notifications, booker_id, vendor_id, booking_id, test_case
        )

        tasks = await get_tasks(conn)
        self._check_tasks(tasks, test_case)


class BookingCancellationNotificationTestCase(enum.Enum):
    PAID_DIRECT_BOOKING_HAS_REFUND_AND_CLOSED_BY_GUEST = enum.auto()
    PAID_DIRECT_BOOKING_HAS_NO_REFUND_AND_CLOSED_BY_GUEST = enum.auto()
    PAID_DIRECT_BOOKING_CLOSED_BY_VENDOR = enum.auto()
    UNPAID_DIRECT_BOOKING_CLOSED_BY_GUEST = enum.auto()
    UNPAID_BOOKING_REQUEST_CLOSED_BY_GUEST = enum.auto()
    UNPAID_APPROVED_BOOKING_REQUEST_CLOSED_BY_GUEST = enum.auto()
    PAID_BOOKING_REQUEST_WITH_REFUND_CLOSED_BY_GUEST = enum.auto()
    PAID_BOOKING_REQUEST_WITHOUT_REFUND_CLOSED_BY_GUEST = enum.auto()


@pytest.mark.asyncio
class TestDirectBookingCreatedNotification:
    @staticmethod
    async def _get_booking(conn):
        booking = await conn.fetchrow(
            """
            select  b.booking_id, vendor.account_id as vendor_id, o2.organisation_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    organisation o2 on b.organisation_id = o2.organisation_id
            join    account_organisation_role aor on o2.organisation_id = aor.organisation_id
            join    account vendor on aor.account_id = vendor.account_id
            join    "role" r on aor.role_id = r.role_id
            join    account booker on booker.account_id = rba.account_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            where   b.booking_type = 'DIRECT'::bookingtypes
            and     r.role_type = 'OWNER'::roletype
            and     b.is_afterpay_requested is false
            order by random()
            limit   1;
            """
        )
        assert booking
        return booking

    @staticmethod
    async def _add_team_member(conn, booking):
        team_member_id = await conn.fetchval(
            """
            with _account as (
                select  a.account_id
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                order by random()
                limit   1
            )
            insert into account_organisation_role(account_id, organisation_id, role_id)
            select  a.account_id
            ,       $1
            ,       2
            from    _account a
            returning account_id;
            """,
            booking['organisation_id'],
        )
        assert team_member_id
        return team_member_id

    @pytest.mark.parametrize(
        'test_case',
        [
            'organisation_only_vendor',
            'organisation_has_team',
        ],
    )
    async def test_direct_booking_created_notification(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_booking(conn)
        booking_id = booking['booking_id']
        vendor_id = booking['vendor_id']

        # remove all organisation members except the vendor
        await conn.execute(
            """
            with selected_accounts as (
                select  aor.account_id
                from    account_organisation_role aor
                join    organisation o on aor.organisation_id = o.organisation_id
                join    booking b on o.organisation_id = b.organisation_id
                join    "role" r on aor.role_id = r.role_id
                where   b.booking_id = $1
                and     r.role_type != 'OWNER'::roletype
            )
            delete from account_organisation_role aor
            where aor.account_id = (select account_id from selected_accounts);
            """,
            booking_id,
        )
        team_member_id = None

        if test_case == 'organisation_has_team':
            team_member_id = await self._add_team_member(conn, booking)

        # update booking to draft
        await conn.execute(
            """
            update  booking b
            set     booking_status = 'DRAFT'::bookingstatuses
            where   b.booking_id = $1;
            """,
            booking_id,
        )

        # truncate event_notification table
        await truncate_table(conn, 'event_notification')

        # update draft booking status to pending to trigger the procedure
        await conn.execute(
            """
            update  booking b
            set     booking_status = 'PENDING'::bookingstatuses
            where   b.booking_id = $1;
            """,
            booking_id,
        )

        # Check notifications were created for the vendor
        # and for the organisation members
        notifications = await get_notifications(conn)
        assert (
            len(notifications) == 1
            if test_case == 'organisation_only_vendor'
            else 2
        )

        for notification in notifications:
            assert (
                notification.get('event_name')
                == EventNames.DIRECT_BOOKING_CREATED.value
            )
            assert notification.get('account_id') in (
                vendor_id,
                team_member_id,
            )

        # check no emails are sent
        tasks = await get_tasks(conn)
        assert not tasks


@pytest.mark.asyncio
class TestBookingRequestApprovedNotification:
    @staticmethod
    async def _get_booking(conn):
        booking = await conn.fetchrow(
            """
            select  o.booking_id
            ,       vendor.account_id as vendor_id
            ,       org.organisation_id
            ,       booker.account_id as booker_id
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            join    "space" s on b.space_id = s.space_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    account booker on booker.account_id = rba.account_id
            join    organisation org on org.organisation_id = b.organisation_id
            join    account_organisation_role aor on aor.organisation_id = org.organisation_id
            join    account vendor on vendor.account_id = aor.account_id
            join    "role" r on aor.role_id = r.role_id
            where   b.booking_type = 'REQUEST'::bookingtypes
            and     o.order_status = 'PENDING'::orderstatuses
            and     o.order_state = 'HOST_APPROVAL'::orderstates
            and     b.is_afterpay_requested is false
            and     r.role_type = 'OWNER'::roletype
            and     rba.relation_type = 'booker'::bookingaccountrelationtypes
            and     s.is_active is true
            order by random()
            limit   1;
            """
        )
        assert booking
        return booking

    @staticmethod
    def _check_notifications(
        notifications, test_case, booker_id, vendor_id, organisation_id
    ):
        if test_case == 'booking_request_approved':
            """
            1. Action card `booking_request_created_for_host` must be in status performed
            2. New notification for the guest `booking_request_approved`
            3. New action card for the guest `booking_unpaid`
            """

            assert len(notifications) == 3
            for notification in notifications:
                if (
                    notification.get('event_name')
                    == EventNames.BOOKING_REQUEST_CREATED_FOR_HOST.value
                ):
                    assert (
                        notification.get('event_type')
                        == EventTypes.ACTION.value
                    )
                    assert notification.get('account_id') == vendor_id
                    assert (
                        notification.get('organisation_id') == organisation_id
                    )
                    assert (
                        notification.get('event_status')
                        == EventStatuses.PERFORMED.value
                    )
                    assert not notification.get('is_read')
                    assert notification.get('is_deleted')
                elif (
                    notification.get('event_name')
                    == EventNames.BOOKING_REQUEST_APPROVED.value
                ):
                    assert (
                        notification.get('event_type')
                        == EventTypes.NOTIFICATION.value
                    )
                    assert notification.get('account_id') == booker_id
                    assert not notification.get('organisation_id')
                    assert (
                        notification.get('event_status')
                        == EventStatuses.EXPIRED.value
                    )
                    assert not notification.get('is_read')
                    assert not notification.get('is_deleted')
                else:
                    assert (
                        notification.get('event_type')
                        == EventTypes.ACTION.value
                    )
                    assert notification.get('account_id') == booker_id
                    assert not notification.get('organisation_id')
                    assert (
                        notification.get('event_status')
                        == EventStatuses.ACTIVE.value
                    )
                    assert not notification.get('is_read')
                    assert not notification.get('is_deleted')
        elif test_case == 'post_payment_request_approved':
            """
            1. Action card `booking_request_created_for_host` must be in status performed
            2. New notification for the guest `booking_request_approved`
            """

            assert len(notifications) == 2
            for notification in notifications:
                if (
                    notification.get('event_name')
                    == EventNames.BOOKING_REQUEST_CREATED_FOR_HOST.value
                ):
                    assert (
                        notification.get('event_type')
                        == EventTypes.ACTION.value
                    )
                    assert notification.get('account_id') == vendor_id
                    assert (
                        notification.get('organisation_id') == organisation_id
                    )
                    assert (
                        notification.get('event_status')
                        == EventStatuses.PERFORMED.value
                    )
                    assert not notification.get('is_read')
                    assert notification.get('is_deleted')
                else:
                    assert (
                        notification.get('event_type')
                        == EventTypes.NOTIFICATION.value
                    )
                    assert notification.get('account_id') == booker_id
                    assert not notification.get('organisation_id')
                    assert (
                        notification.get('event_status')
                        == EventStatuses.EXPIRED.value
                    )
                    assert not notification.get('is_read')
                    assert not notification.get('is_deleted')
        else:
            """
            1. Action card `booking_request_created_for_host` must be in status performed
            2. New notification for the guest `booking_request_approved`
            3. New action card for the host `space_activated`
            """

            assert len(notifications) == 3
            for notification in notifications:
                if (
                    notification.get('event_name')
                    == EventNames.BOOKING_REQUEST_CREATED_FOR_HOST.value
                ):
                    assert (
                        notification.get('event_type')
                        == EventTypes.ACTION.value
                    )
                    assert notification.get('account_id') == vendor_id
                    assert (
                        notification.get('organisation_id') == organisation_id
                    )
                    assert (
                        notification.get('event_status')
                        == EventStatuses.PERFORMED.value
                    )
                    assert not notification.get('is_read')
                    assert notification.get('is_deleted')
                elif (
                    notification.get('event_name')
                    == EventNames.BOOKING_REQUEST_APPROVED.value
                ):
                    assert (
                        notification.get('event_type')
                        == EventTypes.NOTIFICATION.value
                    )
                    assert notification.get('account_id') == booker_id
                    assert not notification.get('organisation_id')
                    assert (
                        notification.get('event_status')
                        == EventStatuses.EXPIRED.value
                    )
                    assert not notification.get('is_read')
                    assert not notification.get('is_deleted')
                else:
                    assert (
                        notification.get('event_type')
                        == EventTypes.ACTION.value
                    )
                    assert notification.get('account_id') == vendor_id
                    assert (
                        notification.get('organisation_id') == organisation_id
                    )
                    assert (
                        notification.get('event_status')
                        == EventStatuses.ACTIVE.value
                    )
                    assert not notification.get('is_read')
                    assert not notification.get('is_deleted')

    @staticmethod
    def _check_tasks(tasks, test_case):
        if test_case == 'booking_request_approved':
            """
            1. Email event `booking_request_approved` for the guest
            """

            assert len(tasks) == 1  # booking approved for booker
            for task in tasks:
                assert (
                    task.get('event_name')
                    == EventNames.BOOKING_REQUEST_APPROVED.value
                )
        elif test_case == 'prospect_booking_approved':
            """
            1. Email event `prospect_request_approved_for_guest` for the guest
            1. Email event `prospect_request_approved_for_host` for the vendor
            """

            assert len(tasks) == 2
            for task in tasks:
                assert task.get('event_name') in (
                    EventNames.PROSPECT_REQUEST_APPROVED_FOR_GUEST.value,
                    EventNames.PROSPECT_REQUEST_APPROVED_FOR_HOST.value,
                )
        else:
            """
            1. Email event `post_payment_confirmation_for_host` for the vendor
            2. Email event `post_payment_request_approved` for the guest
            3. Email event `order_paid` for the guest
            """

            assert len(tasks) == 3
            for task in tasks:
                assert task.get('event_name') in [
                    EventNames.ORDER_PAID.value,
                    EventNames.POST_PAYMENT_CONFIRMATION_FOR_HOST.value,
                    EventNames.POST_PAYMENT_REQUEST_APPROVED.value,
                ]

                if task['event_name'] == EventNames.ORDER_PAID.value:
                    assert task['payload'].get('calendar')

    @pytest.mark.parametrize(
        'test_case',
        [
            'booking_request_approved',
            'post_payment_request_approved',
            'prospect_booking_approved',
        ],
    )
    async def test_booking_request_approved_notification_for_guests(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_booking(conn)
        booking_id = booking['booking_id']
        booker_id = booking['booker_id']
        vendor_id = booking['vendor_id']
        organisation_id = booking['organisation_id']

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # insert `booking_request_created_for_host` notification for vendor
        # (this event must be set to expired after test)
        await conn.execute(
            """
            insert into event_notification(
                account_id, venue_id, space_id, booking_id, organisation_id, event_name, event_type, event_status
            )
            values (
                $1
            ,   (select s.venue_id from "space" s join booking b on s.space_id = b.space_id where b.booking_id = $2)
            ,   (select space_id from booking where booking_id = $2)
            ,   $2
            ,   $3
            ,   'booking_request_created_for_host'::eventnames
            ,   'ACTION'::eventtypes
            ,   'ACTIVE'::eventstatuses
            );
            """,
            vendor_id,
            booking_id,
            organisation_id,
        )

        if test_case == 'post_payment_request_approved':
            # set post payment
            await conn.execute(
                """
                update  booking b
                set     is_afterpay_requested = true
                where   b.booking_id = $1;
                """,
                booking_id,
            )

        if test_case == 'prospect_booking_approved':
            # make booking prospect
            await make_prospect_booking(conn, booking_id)

        # approve the booking
        await conn.execute(
            """
            update      "order" o
            set         order_state = 'PAYMENT_PENDING'::orderstates
            where       o.booking_id = $1;
            """,
            booking_id,
        )

        notifications = await get_notifications(conn)
        self._check_notifications(
            notifications, test_case, booker_id, vendor_id, organisation_id
        )

        tasks = await get_tasks(conn)
        self._check_tasks(tasks, test_case)


@pytest.mark.asyncio
class TestBookingPassedNotification:
    @staticmethod
    async def _run_assertions(conn):
        assert (
            await conn.fetchval(
                """
            select  count(1)
            from    event_notification en
            where   en.event_name = 'booking_passed'::eventnames
            and     en.event_type = 'NOTIFICATION'::eventtypes
            and     en.event_status = 'EXPIRED'::eventstatuses
            and     en.organisation_id is null;
            """
            )
            == 2
        )  # booking passed notification for the booker and payer

        assert (
            await conn.fetchval(
                """
            select  count(1)
            from    event_notification en
            where   en.event_name = 'booking_passed'::eventnames
            and     en.event_type = 'NOTIFICATION'::eventtypes
            and     en.event_status = 'EXPIRED'::eventstatuses
            and     en.organisation_id is not null;
            """
            )
            == 2
        )  # booking passed notification for the host and team member

    @pytest.mark.parametrize(
        'test_case',
        [
            'normal_booking',
            'post_payment_booking',
        ],
    )
    async def test_booking_passed_notification(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        # get random booking (DIRECT, PAID)
        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            left join rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'payer'::bookingaccountrelationtypes
            where   b.booking_type = 'DIRECT'::bookingtypes
            and     b.booking_status = 'PAID'::bookingstatuses
            and     o.order_status = 'PAID'::orderstatuses
            and     o.order_state = 'PAID'::orderstates
            and     rba.account_id is null
            and     b.is_afterpay_requested is false
            order by random()
            limit   1;
            """
        )
        assert booking
        booking_id = booking['booking_id']

        if test_case == 'post_payment_booking':
            await conn.execute(
                """
                update booking set is_afterpay_requested = true where booking_id = $1;
                """,
                booking_id,
            )

        # insert booking payer to test notification for both booker and payer
        await conn.execute(
            """
            insert into rel_booking_account(account_id, booking_id, relation_type)
            select  a.account_id, $1, 'payer'::bookingaccountrelationtypes
            from    account a
            left join    rel_booking_account rba on a.account_id = rba.account_id
            where   rba.account_id is null
            limit   1
            returning account_id;
            """,
            booking_id,
        )

        # insert team member to test notification for all team members
        await conn.execute(
            """
            insert into account_organisation_role(account_id, organisation_id, role_id)
            select  a.account_id
            ,       $1
            ,       2
            from    account a
            left join    account_organisation_role aor on a.account_id = aor.account_id
            where   aor.account_id is null
            order by random()
            limit   1;
            """,
            booking['organisation_id'],
        )

        # set the bookings slots to the past
        await conn.execute(
            """
            update      booking b
            set         booking_start = now() - interval '1 day 2 hours'
            ,           booking_end = now() - interval '1 day'
            ,           slot_start = now() - interval '1 day 2 hours'
            ,           slot_end = now() - interval '1 day'
            where       b.booking_id = $1;
            """,
            booking_id,
        )

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # trigger the cron job manually
        await conn.execute(
            """
            select * from booking_check_event_passed();
            """
        )

        status = await conn.fetchrow(
            """
            select  b.booking_status, o.order_status, o.order_state, oi.order_item_status
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            where   b.booking_id = $1
            limit   1;
            """,
            booking_id,
        )
        assert status
        assert status.get('booking_status') == BookingStatusTypes.PASSED.value
        assert (
            status.get('order_status') == OrderStatusTypes.PAID.value
            if test_case == 'normal_booking'
            else OrderStatusTypes.PASSED.value
        )
        assert status.get('order_state') == OrderStateTypes.PAID.value
        assert status.get('order_item_status') == OrderItemStatuses.PAID.value

        if test_case == 'post_payment_booking':
            assert (
                await conn.fetchval(
                    """
                select  count(1)
                from    event_notification en
                where   en.event_name = 'booking_unpaid'::eventnames
                and     en.event_type = 'ACTION'::eventtypes
                and     en.event_status = 'ACTIVE'::eventstatuses;
                """
                )
                == 1
            )  # unpaid booking action card for the vendor

        await self._run_assertions(conn)

        if test_case == 'normal_booking':
            # run the trigger again to check it works only one time
            await conn.execute(
                """
                select * from booking_check_event_passed();
                """
            )
            await self._run_assertions(conn)


@pytest.mark.asyncio
class TestBookingRequestCreatedNotification:
    @pytest.mark.parametrize(
        'test_case,number_of_tasks',
        [
            ('users_have_no_disabled_notifications', 3),
            ('booker_has_disabled_notification', 2),
            ('vendor_has_disabled_notification', 2),
            ('prospect_booking_request', 3),
            ('change_request_created_for_host', 3),
        ],
    )
    async def test_booking_request_created_notification(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        number_of_tasks,
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'task_queue')

        # get random booking (REQUEST)
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            and     rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    organisation o2 on b.organisation_id = o2.organisation_id
            join    account_organisation_role aor on o2.organisation_id = aor.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    account a on aor.account_id = a.account_id
            where   b.booking_type = 'REQUEST'::bookingtypes
            and     b.booking_status = 'PENDING'::bookingstatuses
            and     o.order_state != 'HOST_APPROVAL'::orderstates
            and     r.role_type = 'OWNER'::roletype
            order by random()
            limit   1;
            """
        )
        assert booking_id

        # update order to draft
        await conn.execute(
            """
            update  "order" o
            set     order_status = 'DRAFT'::orderstatuses
            where   o.booking_id = $1;
            """,
            booking_id,
        )

        # define the vendor ID and the booker ID
        participants = await conn.fetchrow(
            """
            select  vendor.account_id as vendor_id, booker.account_id as booker_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    account as booker on rba.account_id = booker.account_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    account as vendor on aor.account_id = vendor.account_id
            where   b.booking_id = $1
            and     r.role_type = 'OWNER'::roletype;
            """,
            booking_id,
        )
        assert participants
        vendor_id = participants['vendor_id']
        booker_id = participants['booker_id']
        assert vendor_id
        assert booker_id

        if test_case == 'booker_has_disabled_notification':
            await disable_notification(
                conn, booker_id, 'booking_request_created_for_customer'
            )
        elif test_case == 'vendor_has_disabled_notification':
            await disable_notification(
                conn, vendor_id, 'booking_request_created_for_host'
            )

        # clean tables from the mock data
        await conn.execute(
            """
            delete from account_organisation_role
            where account_id != $1;
            """,
            vendor_id,
        )
        # add a team member
        team_member = await conn.fetchrow(
            """
            insert into account_organisation_role(account_id, organisation_id, role_id)
            values(
                (
                    select  a.account_id
                    from    account a
                    left join account_organisation_role aor on a.account_id = aor.account_id
                    where   aor.account_id is null
                    order by random()
                    limit   1
                ),
                (
                    select  o.organisation_id
                    from    organisation o
                    join    booking b on o.organisation_id = b.organisation_id
                    where   b.booking_id = $1
                ),
                (
                    select  r.role_id
                    from    "role" r
                    where   r.role_type = 'VENUE_MANAGER'::roletype
                )
            )
            returning *;
            """,
            booking_id,
        )
        assert team_member
        team_member_id = team_member['account_id']
        assert team_member_id

        if test_case == 'prospect_booking_request':
            await conn.execute(
                """
                update  "space" s
                set     is_prospect = true
                where   s.space_id = (
                            select space_id from booking where booking_id = $1
                        );
                """,
                booking_id,
            )
        elif test_case == 'change_request_created_for_host':
            await conn.execute(
                """
                update  booking b
                set     origin_id = (
                            select  b2.booking_id
                            from    booking b2
                            where   b2.booking_id != $1
                            order by random()
                            limit   1
                        )
                ,       is_on_change_mode = true
                where   b.booking_id = $1;
                """,
                booking_id,
            )

        await truncate_table(conn, 'event_notification')
        # update order state to host approval to trigger the procedure
        await conn.execute(
            """
            update  "order" o
            set     order_state = 'HOST_APPROVAL'::orderstates
            ,       order_status = 'PENDING'::orderstatuses
            where   o.booking_id = $1;
            """,
            booking_id,
        )

        # check the `event_notification` table was populated by two records
        notifications = await get_notifications(conn)
        assert notifications

        assert (
            len(notifications) == 2
            if test_case != 'vendor_has_disabled_notification'
            else 1
        )

        # check the notifications are created for the correct users
        notification_account_ids = {
            notification['account_id'] for notification in notifications
        }
        recipient_ids = [vendor_id, team_member_id]
        if test_case == 'vendor_has_disabled_notification':
            recipient_ids.remove(vendor_id)
        assert sorted(notification_account_ids) == sorted(recipient_ids)

        # check the notifications structure
        for notification in notifications:
            if test_case == 'change_request_created_for_host':
                assert (
                    notification['event_name']
                    == EventNames.CHANGE_REQUEST_CREATED_FOR_HOST.value
                )
            else:
                assert (
                    notification['event_name']
                    == EventNames.BOOKING_REQUEST_CREATED_FOR_HOST.value
                )
            assert notification['account_id'] in recipient_ids
            assert notification['event_type'] == EventTypes.ACTION.value
            assert notification['event_status'] == EventStatuses.ACTIVE.value

        # check the email tasks are created correctly
        tasks = await get_tasks(conn)
        assert tasks
        assert len(tasks) == number_of_tasks

        if test_case == 'booker_has_disabled_notification':
            expected_event_names = [
                EventNames.BOOKING_REQUEST_CREATED_FOR_HOST.value,
            ]
        elif test_case == 'prospect_booking_request':
            expected_event_names = [
                EventNames.PROSPECT_REQUEST_CREATED_FOR_CUSTOMER.value,
                EventNames.PROSPECT_REQUEST_CREATED_FOR_HOST.value,
            ]
        elif test_case == 'change_request_created_for_host':
            expected_event_names = [
                EventNames.CHANGE_REQUEST_CREATED_FOR_CUSTOMER.value,
                EventNames.CHANGE_REQUEST_CREATED_FOR_HOST.value,
            ]
        else:
            expected_event_names = [
                EventNames.BOOKING_REQUEST_CREATED_FOR_CUSTOMER.value,
                EventNames.BOOKING_REQUEST_CREATED_FOR_HOST.value,
            ]

        for task in tasks:
            task_event = task['event_name']
            assert task_event in expected_event_names


@pytest.mark.asyncio
class TestBookingRefundedNotification:
    @staticmethod
    async def _get_booking(conn):
        booking = await conn.fetchrow(
            """
            select  b.booking_id
            ,       vendor.account_id as vendor_id
            ,       booker.account_id as booker_id
            ,       org.organisation_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    account vendor on aor.account_id = vendor.account_id
            join    account booker on booker.account_id = rba.account_id
            where   b.booking_type = 'DIRECT'::bookingtypes
            and     b.booking_status = 'PAID'::bookingstatuses
            and     o.order_status not in ('CANCELLED', 'REFUNDED')
            and     b.is_afterpay_requested is false
            and     r.role_type = 'OWNER'::roletype
            and     rba.relation_type = 'booker'::bookingaccountrelationtypes
            order by random()
            limit   1;
            """
        )
        assert booking

        # remove possible payers
        await conn.execute(
            """
            delete  from rel_booking_account
            where   booking_id = $1 and relation_type = 'payer'::bookingaccountrelationtypes;
            """,
            booking['booking_id'],
        )
        return booking

    @staticmethod
    async def _add_payer(conn, booking):
        await conn.execute(
            """
            with _account as (
                select  a.account_id
                from    account a
                left join rel_booking_account rba on a.account_id = rba.account_id
                where   rba.account_id is null
                order by random()
                limit   1
            )
            insert into rel_booking_account(account_id, booking_id, relation_type)
            select  a.account_id
            ,       $1
            ,       'payer'::bookingaccountrelationtypes
            from    _account a;
            """,
            booking['booking_id'],
        )

    async def test_booking_refunded_notification(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_booking(conn)
        booking_id = booking['booking_id']
        await self._add_payer(conn, booking)

        await truncate_table(conn, 'event_notification')

        # cancel the order and set the refund amount
        await conn.execute(
            """
            with updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            updated_order_item as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                ,           refund_id= 'u53923wtgskv'
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'REFUNDED'::orderstatuses
            ,           order_state = 'CLOSED_BY_HOST'::orderstates
            ,           refunded_total = o.total_paid
            where       o.booking_id = $1
            """,
            booking_id,
        )

        notifications = await get_notifications(conn)
        assert len(notifications) == 4  # + 2 booking canceled notifications

        # check the notifications structure
        for notification in notifications[2:]:
            assert (
                notification['event_name'] == EventNames.BOOKING_REFUNDED.value
            )
            assert notification['event_type'] == EventTypes.NOTIFICATION.value
            assert notification['event_status'] == EventStatuses.EXPIRED.value

        # run the trigger again to check it works only one time
        await conn.execute(
            """
            with updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
            ),
            updated_order_item as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                ,           refund_id= 'u53923wtgskv'
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'REFUNDED'::orderstatuses
            ,           order_state = 'CLOSED_BY_HOST'::orderstates
            ,           refunded_total = o.total_paid
            where       o.booking_id = $1
            """,
            booking_id,
        )
        notifications = await get_notifications(conn)
        assert len(notifications) == 4  # + 2 booking canceled notifications


@pytest.mark.asyncio
class TestBookingUnpaidNotification:
    @staticmethod
    async def _get_booking(conn):
        booking = await conn.fetchrow(
            """
            select  b.booking_id
            ,       booker.account_id as booker_id
            ,       vendor.account_id as vendor_id
            ,       org.organisation_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    account booker on rba.account_id = booker.account_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    account vendor on vendor.account_id = aor.account_id
            where   b.booking_type = 'DIRECT'::bookingtypes
            and     o.order_state != 'PAYMENT_PENDING'::orderstates
            and     b.is_afterpay_requested is false
            and     rba.relation_type = 'booker'::bookingaccountrelationtypes
            and     r.role_type = 'OWNER'::roletype
            order by random()
            limit   1;
            """
        )
        assert booking
        return booking

    @staticmethod
    def _check_notifications(notifications, test_case, booker_id):
        if test_case == 'normal_booking_unpaid_notification':
            """
            The booking unpaid notification should be created for the booker
            """

            assert len(notifications) == 1

            assert notifications[0].get('account_id') == booker_id
            assert (
                notifications[0].get('event_name')
                == EventNames.BOOKING_UNPAID.value
            )
            assert (
                notifications[0].get('event_type') == EventTypes.ACTION.value
            )
            assert (
                notifications[0].get('event_status')
                == EventStatuses.ACTIVE.value
            )
            assert not notifications[0].get('organisation_id')
        else:
            assert not notifications

    @pytest.mark.parametrize(
        'test_case',
        [
            'normal_booking_unpaid_notification',
            'prospect_booking',
            'post_payment_booking',
        ],
    )
    async def test_booking_unpaid_notification(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'event_notification')

        booking = await self._get_booking(conn)
        booking_id = booking['booking_id']
        booker_id = booking['booker_id']

        if test_case == 'prospect_booking':
            await make_prospect_booking(conn, booking_id)
        elif test_case == 'post_payment_booking':
            await conn.execute(
                """
                update  booking b
                set     is_afterpay_requested = true
                where   b.booking_id = $1;
                """,
                booking_id,
            )

        # update order status and state to pending
        await conn.execute(
            """
            update      "order" o
            set         order_status = 'PENDING'::orderstatuses
            ,           order_state = 'PAYMENT_PENDING'::orderstates
            where       o.booking_id = $1
            """,
            booking_id,
        )

        notifications = await get_notifications(conn)
        self._check_notifications(notifications, test_case, booker_id)


@pytest.mark.asyncio
class TestFirstOrganisationCreated:
    @pytest.mark.parametrize(
        'user_role,expected_emails,has_notification_disabled',
        [
            (RoleType.OWNER, 1, False),
            (RoleType.OWNER, 0, True),
            (RoleType.VENUE_MANAGER, 0, False),
        ],
    )
    async def test_first_organisation_created(
        self,
        db_protocol_rollback,  # conftest fixture
        user_role,
        expected_emails,
        has_notification_disabled,
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'task_queue')

        # get random user without organisation
        account_id = await conn.fetchval(
            """
            select  a.account_id
            from    account a
            left join account_organisation_role aor on a.account_id = aor.account_id
            where   aor.account_id is null
            order by random()
            limit   1;
            """
        )
        assert account_id

        if has_notification_disabled:
            await disable_notification(
                conn, account_id, 'first_organisation_created'
            )

        if user_role == RoleType.OWNER:
            # insert account organisation record (simulation of the organisation creation flow)
            await conn.execute(
                """
                with deleted_account_organisation_role as (
                    delete from account_organisation_role
                    where organisation_id = (
                        select organisation_id from account_organisation_role order by random() limit 1
                    )
                    returning organisation_id
                )
                insert into account_organisation_role(account_id, organisation_id, role_id)
                values(
                    $1,
                    (select organisation_id from deleted_account_organisation_role limit 1),
                    (select role_id from "role" where role_type = 'OWNER'::roletype)
                )
                """,
                account_id,
            )
        else:
            # insert team member (trigger must not be fired)
            await conn.execute(
                """
                insert into account_organisation_role(account_id, organisation_id, role_id)
                values(
                    $1,
                    (select  organisation_id from account_organisation_role order by random() limit 1),
                    (select role_id from "role" where role_type = 'VENUE_MANAGER'::roletype)
                )
                """,
                account_id,
            )

        tasks = await get_tasks(conn)

        if not has_notification_disabled:
            assert len(tasks) == expected_emails
            assert (
                tasks[0]['event_name']
                == EventNames.FIRST_ORGANISATION_CREATED.value
                if expected_emails
                else True
            )
        else:
            assert not tasks


@pytest.mark.asyncio
class TestFirstVenueCreatedActionCard:
    @staticmethod
    async def _get_random_user(conn):
        account_id = await conn.fetchval(
            """
            select  a.account_id
            from    account a
            left join account_organisation_role aor on a.account_id = aor.account_id
            where   aor.account_id is null
            order by random()
            limit   1;
            """,
        )
        return account_id

    async def test_first_venue_created_action(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        # get random user without organisation
        vendor_id = await self._get_random_user(conn)
        assert vendor_id

        # create an organisation record
        organisation_id = await conn.fetchval(
            """
            insert into organisation(
                organisation_type, organisation_name, coc, coc_geo_id, vat_number, vat_rate,
                is_finance_coc_geo, finance_geo_id, finance_email, service_fee, is_update_allowed
            )
            values(
                'PUBLIC'::organisationtypes,
                'Test organisation',
                71620850,
                (select geo_id from geo order by random() limit 1),
                'NL858786692B01',
                21,
                false,
                (select geo_id from geo order by random() limit 1),
                'test@asq.global',
                15,
                false
            )
            returning organisation_id;
            """
        )
        assert organisation_id

        # clean the event_notification table
        await truncate_table(conn, 'event_notification')

        # become a vendor (insert account_organisation_role record for the selected user)
        await conn.execute(
            """
            insert into account_organisation_role(account_id, organisation_id, role_id)
            values (
                $1,
                $2,
                (select role_id from "role" where role_type = 'OWNER'::roletype)
            );
            """,
            vendor_id,
            organisation_id,
        )

        notifications = await get_notifications(conn)
        assert notifications
        assert len(notifications) == 1

        assert (
            notifications[0]['event_name']
            == EventNames.FIRST_VENUE_CREATED.value
        )
        assert notifications[0]['account_id'] == vendor_id

        # https://asq.atlassian.net/browse/WM-2011

        # create a team member
        # get random user without organisation
        team_member_id = await self._get_random_user(conn)
        assert team_member_id

        await conn.execute(
            """
            insert into account_organisation_role(account_id, organisation_id, role_id)
            values(
                $1,
                $2,
                (select role_id from "role" where role_type = 'VENUE_MANAGER'::roletype)
            );
            """,
            team_member_id,
            organisation_id,
        )

        notifications = await get_notifications(conn)
        assert notifications
        # must still remain 1 record for `first_venue_created` (no duplications are created)
        # second event is created for the team member invitation
        assert len(notifications) == 2
        assert notifications[0]['account_id'] == vendor_id


@pytest.mark.asyncio
class TestSpaceAgendaSyncActionCard:
    @staticmethod
    async def _get_space_id(conn, account_id):
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            join    "role" r on aor.role_id = r.role_id
            left join space_calendar sc on s.space_id = sc.space_id
            where   a.account_id = $1
            and     r.role_type = 'OWNER'::roletype
            and     sc.space_id is null
            order by random()
            limit   1;
            """,
            account_id,
        )
        assert space_id

        await conn.execute(
            """
            update  "space" s
            set     is_active = false
            where   s.space_id = $1;
            """,
            space_id,
        )
        return space_id

    @pytest.mark.parametrize(
        'test_case',
        [
            'space_agenda_is_not_synchronized_yet',
            'space_agenda_is_already_synchronized',
        ],
    )
    async def test_space_agenda_sync_action_card_on_space_activation(
        self,
        db_protocol_rollback,  # conftest fixture
        get_vendor,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        # clean the event_notification table
        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'space_calendar', is_cascade=True)

        # get deactivated space ID
        space_id = await self._get_space_id(conn, get_vendor.account_id)

        if test_case == 'space_agenda_is_already_synchronized':
            access_id = await conn.fetchval(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, provider_name, provider_service
                )
                select $1, $2, 'ttt', 'ttt', 'ttt', 'ttt', 'ttt'
                returning space_calendar_access_id;
                """,
                get_vendor.account_id,
                space_id,
            )
            assert access_id
            await conn.execute(
                """
                insert into space_calendar(
                    space_id, calendar_id, space_calendar_access_id, calendar_name, is_deleted, is_synchronized, is_new
                )
                select $1, 'ttt', $2, 'ttt', false, true, true;
                """,
                space_id,
                access_id,
            )

        # activate space
        await conn.execute(
            """
            update  "space" s
            set     is_active = true
            where   s.space_id = $1;
            """,
            space_id,
        )

        notifications = await get_notifications(conn)
        assert bool(notifications) == (
            test_case == 'space_agenda_is_not_synchronized_yet'
        )

        if test_case == 'space_agenda_is_not_synchronized_yet':
            # check action card is created
            assert (
                notifications[0]['event_name']
                == EventNames.SPACE_AGENDA_IS_NOT_SYNCHRONIZED.value
            )
            assert notifications[0]['event_type'] == EventTypes.ACTION.value
            assert (
                notifications[0]['event_status'] == EventStatuses.ACTIVE.value
            )
            assert notifications[0]['account_id'] == get_vendor.account_id

            # deactivate space again
            await conn.execute(
                """
                update  "space" s
                set     is_active = false
                where   s.space_id = $1;
                """,
                space_id,
            )

            notifications = await get_notifications(conn)
            assert len(notifications) == 1
            assert (
                notifications[0]['event_name']
                == EventNames.SPACE_AGENDA_IS_NOT_SYNCHRONIZED.value
            )
            assert (
                notifications[0]['event_status']
                == EventStatuses.PERFORMED.value
            )

    @pytest.mark.parametrize(
        'test_case',
        [
            'space_agenda_is_synchronized',
        ],
    )
    async def test_space_agenda_sync_action_card_on_calendar_sync(
        self,
        db_protocol_rollback,  # conftest fixture
        get_vendor,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        # clean the event_notification table
        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'space_calendar', is_cascade=True)

        # get deactivated space ID
        space_id = await self._get_space_id(conn, get_vendor.account_id)

        # activate space
        await conn.execute(
            """
            update  "space" s
            set     is_active = true
            where   s.space_id = $1;
            """,
            space_id,
        )

        access_id = await conn.fetchval(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, provider_name, provider_service
            )
            select $1, $2, 'ttt', 'ttt', 'ttt', 'ttt', 'ttt'
            returning space_calendar_access_id;
            """,
            get_vendor.account_id,
            space_id,
        )
        assert access_id
        await conn.execute(
            """
            insert into space_calendar(
                space_id, calendar_id, space_calendar_access_id, calendar_name, is_deleted, is_synchronized, is_new
            )
            select $1, 'ttt', $2, 'ttt', false, false, true;
            """,
            space_id,
            access_id,
        )

        notifications = await get_notifications(conn)
        assert notifications
        assert len(notifications) == 1

        # check action card is created
        assert (
            notifications[0]['event_name']
            == EventNames.SPACE_AGENDA_IS_NOT_SYNCHRONIZED.value
        )
        assert notifications[0]['event_type'] == EventTypes.ACTION.value
        assert notifications[0]['event_status'] == EventStatuses.ACTIVE.value
        assert notifications[0]['account_id'] == get_vendor.account_id

        # sync calendar
        await conn.execute(
            """
            update  space_calendar sc
            set     is_synchronized = true
            where   sc.space_id = $1;
            """,
            space_id,
        )

        notifications = await get_notifications(conn)
        assert len(notifications) == 1
        assert (
            notifications[0]['event_name']
            == EventNames.SPACE_AGENDA_IS_NOT_SYNCHRONIZED.value
        )
        assert (
            notifications[0]['event_status'] == EventStatuses.PERFORMED.value
        )

        # unsync calendar
        await conn.execute(
            """
            update  space_calendar sc
            set     is_synchronized = false
            where   sc.space_id = $1;
            """,
            space_id,
        )

        notifications = await get_notifications(conn)
        assert len(notifications) == 1
        assert (
            notifications[0]['event_name']
            == EventNames.SPACE_AGENDA_IS_NOT_SYNCHRONIZED.value
        )
        assert notifications[0]['event_status'] == EventStatuses.ACTIVE.value


@pytest.mark.asyncio
class TestSendBookingCanceledEmails:
    @staticmethod
    async def _get_booking(conn, test_case):
        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            where   b.booking_type = 'REQUEST'::bookingtypes
            and     o.order_state = 'HOST_APPROVAL'::orderstates
            and     o.order_status = 'PENDING'::orderstatuses
            order by random()
            limit   1;
            """
        )

        if test_case in (
            'paid_direct_booking_canceled_with_refund',
            'paid_booking_request_canceled_with_refund',
            'paid_direct_booking_canceled_without_refund',
            'paid_booking_request_canceled_without_refund',
        ):
            booking_type = BookingTypes.DIRECT.value
            if test_case in (
                'paid_booking_request_canceled_with_refund',
                'paid_booking_request_canceled_without_refund',
            ):
                booking_type = BookingTypes.REQUEST.value

            await conn.execute(
                """
                with updated_booking as (
                    update  booking b
                    set     booking_type = $2::bookingtypes
                    ,       booking_status = 'PAID'::bookingstatuses
                    where   b.booking_id = $1
                ),
                updated_order_items as (
                    update  order_item oi
                    set     order_item_status = 'PAID'::orderitemstatuses
                    where   oi.booking_id = $1
                )
                update  "order" o
                set     order_status = 'PAID'::orderstatuses
                ,       order_state = 'PAID'::orderstates
                where   o.order_id = $1;
                """,
                booking['booking_id'],
                booking_type,
            )

        assert booking
        return booking

    @staticmethod
    async def _add_team_member(conn, booking):
        await conn.execute(
            """
            with _account as (
                select  a.account_id
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                order by random()
                limit   1
            )
            insert into account_organisation_role(account_id, organisation_id, role_id)
            select  a.account_id
            ,       $1
            ,       2
            from    _account a
            returning account_id;
            """,
            booking['organisation_id'],
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'pending_booking_request_canceled',
            'paid_direct_booking_canceled_with_refund',
            'paid_direct_booking_canceled_without_refund',
            'paid_booking_request_canceled_with_refund',
            'paid_booking_request_canceled_without_refund',
        ],
    )
    async def test_booking_canceled_emails(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_booking(conn, test_case)
        await self._add_team_member(conn, booking)

        await truncate_table(conn, 'task_queue')

        # cancel booking
        order_status = OrderStatusTypes.CANCELLED.value
        if test_case in (
            'paid_direct_booking_canceled_with_refund',
            'paid_booking_request_canceled_with_refund',
        ):
            order_status = OrderStatusTypes.REFUNDED.value
        elif test_case in (
            'paid_direct_booking_canceled_without_refund',
            'paid_booking_request_canceled_without_refund',
        ):
            order_status = OrderStatusTypes.PAID.value

        await conn.execute(
            """
            with updated_booking as (
                update  booking b
                set     booking_status = 'CANCELLED'::bookingstatuses
                where   b.booking_id = $1
            ),
            updated_order_items as (
                update  order_item oi
                set     order_item_status = 'CANCELLED'::orderitemstatuses
                where   oi.booking_id = $1
            )
            update  "order" o
            set     order_status = $2::orderstatuses
            ,       order_state = 'CLOSED_BY_CUSTOMER'::orderstates
            where   o.order_id = $1;
            """,
            booking['booking_id'],
            order_status,
        )

        tasks = await get_tasks(conn)
        assert len(tasks) == 2  # for the host and team member

        for task in tasks:
            if test_case == 'pending_booking_request_canceled':
                assert (
                    task['event_name']
                    == EventNames.BOOKING_REQUEST_CANCELLED.value
                )
            elif test_case in (
                'paid_direct_booking_canceled_with_refund',
                'paid_booking_request_canceled_with_refund',
            ):
                assert (
                    task['event_name']
                    == EventNames.BOOKING_CANCELED_BY_CUSTOMER_WITH_REFUND.value
                )
            elif test_case in (
                'paid_direct_booking_canceled_without_refund',
                'paid_booking_request_canceled_without_refund',
            ):
                assert (
                    task['event_name']
                    == EventNames.BOOKING_CANCELED_BY_CUSTOMER_WITHOUT_REFUND.value
                )


@pytest.mark.asyncio
class TestNotifyProfileDetailsUpdated:
    async def test_notify_profile_details_updated(
        self,
        db_connected_protocol,  # conftest fixture
    ):
        conn = db_connected_protocol.connection

        vendor = await conn.fetchrow(
            """
            select  a.account_id, o.organisation_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            order by random()
            limit   1;
            """
        )
        assert vendor

        account_id = vendor['account_id']
        organisation_id = vendor['organisation_id']

        # add ACTION with status ACTIVE to the account notifications
        await conn.execute(
            """
            insert into event_notification(
                account_id, organisation_id, event_type, event_status, event_name
            )
            select  $1
            ,       $2
            ,       'ACTION'::eventtypes
            ,       'ACTIVE'::eventstatuses
            ,       'update_profile'::eventnames;
            """,
            account_id,
            organisation_id,
        )

        # update account to check the trigger
        await conn.execute(
            """
            update account set ts_updated = now() where account_id = $1;
            """,
            account_id,
        )

        # check the ACTION card become PERFORMED and deleted
        action = await conn.fetchrow(
            """
            select  en.*
            from    event_notification en
            where   en.account_id = $1
            and     en.organisation_id = $2
            and     event_name = 'update_profile'::eventnames;
            """,
            account_id,
            organisation_id,
        )
        assert action.get('is_deleted')
        assert action.get('event_status') == EventStatuses.PERFORMED.value


@pytest.mark.asyncio
class TestNotifyVenueDetailsUpdated:
    async def test_notify_venue_details_updated(
        self,
        db_connected_protocol,  # conftest fixture
    ):
        conn = db_connected_protocol.connection

        vendor = await conn.fetchrow(
            """
            select  a.account_id, o.organisation_id, v.venue_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    venue v on o.organisation_id = v.organisation_id
            order by random()
            limit   1;
            """
        )
        assert vendor

        account_id = vendor['account_id']
        organisation_id = vendor['organisation_id']
        venue_id = vendor['venue_id']

        # add ACTION with status ACTIVE to the account notifications
        await conn.execute(
            """
            insert into event_notification(
                account_id, organisation_id, event_type, event_status, event_name, venue_id
            )
            select  $1
            ,       $2
            ,       'ACTION'::eventtypes
            ,       'ACTIVE'::eventstatuses
            ,       'update_location_details'::eventnames
            ,       $3;
            """,
            account_id,
            organisation_id,
            venue_id,
        )

        # update venue to check the trigger
        await conn.execute(
            """
            update venue set ts_updated = now() where venue_id = $1;
            """,
            venue_id,
        )

        # check the ACTION card become PERFORMED and deleted
        action = await conn.fetchrow(
            """
            select  en.*
            from    event_notification en
            where   en.account_id = $1
            and     en.organisation_id = $2
            and     en.venue_id = $3
            and     event_name = 'update_location_details'::eventnames;
            """,
            account_id,
            organisation_id,
            venue_id,
        )
        assert action.get('is_deleted')
        assert action.get('event_status') == EventStatuses.PERFORMED.value


@pytest.mark.asyncio
class TestNotifySpaceDetailsUpdated:
    async def test_notify_space_details_updated(
        self,
        db_connected_protocol,  # conftest fixture
    ):
        conn = db_connected_protocol.connection

        vendor = await conn.fetchrow(
            """
            select  a.account_id, o.organisation_id, s.space_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    venue v on o.organisation_id = v.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            order by random()
            limit   1;
            """
        )
        assert vendor

        account_id = vendor['account_id']
        organisation_id = vendor['organisation_id']
        space_id = vendor['space_id']

        # add ACTION with status ACTIVE to the account notifications
        await conn.execute(
            """
            insert into event_notification(
                account_id, organisation_id, event_type, event_status, event_name, space_id
            )
            select  $1
            ,       $2
            ,       'ACTION'::eventtypes
            ,       'ACTIVE'::eventstatuses
            ,       'update_space_details'::eventnames
            ,       $3;
            """,
            account_id,
            organisation_id,
            space_id,
        )

        # update venue to check the trigger
        await conn.execute(
            """
            update "space" set ts_updated = now() where space_id = $1;
            """,
            space_id,
        )

        # check the ACTION card become PERFORMED and deleted
        action = await conn.fetchrow(
            """
            select  en.*
            from    event_notification en
            where   en.account_id = $1
            and     en.organisation_id = $2
            and     en.space_id = $3
            and     event_name = 'update_space_details'::eventnames;
            """,
            account_id,
            organisation_id,
            space_id,
        )
        assert action.get('is_deleted')
        assert action.get('event_status') == EventStatuses.PERFORMED.value


@pytest.mark.asyncio
class TestNotifyOrganisationDetailsUpdated:
    async def test_notify_organisation_details_updated(
        self,
        db_connected_protocol,  # conftest fixture
    ):
        conn = db_connected_protocol.connection

        vendor = await conn.fetchrow(
            """
            select  a.account_id, o.organisation_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            order by random()
            limit   1;
            """
        )
        assert vendor

        account_id = vendor['account_id']
        organisation_id = vendor['organisation_id']

        # add ACTION with status ACTIVE to the account notifications
        await conn.execute(
            """
            insert into event_notification(
                account_id, organisation_id, event_type, event_status, event_name
            )
            select  $1
            ,       $2
            ,       'ACTION'::eventtypes
            ,       'ACTIVE'::eventstatuses
            ,       'update_organisation_details'::eventnames;
            """,
            account_id,
            organisation_id,
        )

        # update venue to check the trigger
        await conn.execute(
            """
            update organisation set ts_updated = now() where organisation_id = $1;
            """,
            organisation_id,
        )

        # check the ACTION card become PERFORMED and deleted
        action = await conn.fetchrow(
            """
            select  en.*
            from    event_notification en
            where   en.account_id = $1
            and     en.organisation_id = $2
            and     event_name = 'update_organisation_details'::eventnames;
            """,
            account_id,
            organisation_id,
        )
        assert action.get('is_deleted')
        assert action.get('event_status') == EventStatuses.PERFORMED.value


@pytest.mark.asyncio
class TestChangeRequestApprovedNotification:
    @staticmethod
    async def _get_booking(conn):
        booking = await conn.fetchrow(
            """
            select  o.booking_id
            ,       vendor.account_id as vendor_id
            ,       org.organisation_id
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            join    "space" s on b.space_id = s.space_id
            join    organisation org on org.organisation_id = b.organisation_id
            join    account_organisation_role aor on aor.organisation_id = org.organisation_id
            join    account vendor on vendor.account_id = aor.account_id
            join    "role" r on aor.role_id = r.role_id
            where   b.booking_type = 'REQUEST'::bookingtypes
            and     o.order_status = 'PENDING'::orderstatuses
            and     o.order_state = 'HOST_APPROVAL'::orderstates
            and     b.is_afterpay_requested is false
            and     r.role_type = 'OWNER'::roletype
            and     s.is_active is true
            order   by random()
            limit   1;
            """
        )
        assert booking
        return booking

    @staticmethod
    def _check_notifications(notifications, vendor_id, organisation_id):
        """
        1. Action card `change_request_created_for_host` must be in status performed
        2. New notification for the guest `booking_request_approved`
        3. New action card for the guest `booking_unpaid`
        """

        assert len(notifications) == 3
        for notification in notifications:
            if (
                notification.get('event_name')
                == EventNames.CHANGE_REQUEST_CREATED_FOR_HOST.value
            ):
                assert (
                    notification.get('event_type') == EventTypes.ACTION.value
                )
                assert notification.get('account_id') == vendor_id
                assert notification.get('organisation_id') == organisation_id
                assert (
                    notification.get('event_status')
                    == EventStatuses.PERFORMED.value
                )
                assert not notification.get('is_read')
                assert notification.get('is_deleted')

    @pytest.mark.parametrize(
        'test_case',
        [
            'change_request_approved',
        ],
    )
    async def test_change_request_approved_notification(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_booking(conn)
        booking_id = booking['booking_id']
        vendor_id = booking['vendor_id']
        organisation_id = booking['organisation_id']

        await truncate_table(conn, 'event_notification')
        await truncate_table(conn, 'task_queue')

        # insert `change_request_created_for_host` action card for vendor
        # (this event must be set to performed after test)
        await conn.execute(
            """
            insert into event_notification(
                account_id, venue_id, space_id, booking_id, organisation_id, event_name, event_type, event_status
            )
            values (
                $1
            ,   (select s.venue_id from "space" s join booking b on s.space_id = b.space_id where b.booking_id = $2)
            ,   (select space_id from booking where booking_id = $2)
            ,   $2
            ,   $3
            ,   'change_request_created_for_host'::eventnames
            ,   'ACTION'::eventtypes
            ,   'ACTIVE'::eventstatuses
            );
            """,
            vendor_id,
            booking_id,
            organisation_id,
        )

        # approve the booking
        await conn.execute(
            """
            update      "order" o
            set         order_state = 'PAYMENT_PENDING'::orderstates
            where       o.booking_id = $1;
            """,
            booking_id,
        )

        notifications = await get_notifications(conn)
        self._check_notifications(notifications, vendor_id, organisation_id)


@pytest.mark.asyncio
class TestBeforeEventNotificationInsertTrigger:
    @pytest.mark.parametrize(
        'test_case',
        [
            'event_notification_can_be_inserted',
            'event_notification_can_not_be_inserted',
        ],
    )
    async def test_trigger(
        self,
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        account_id = account_protocol.account.account_id

        await truncate_table(conn, 'event_notification')

        if test_case == 'event_notification_can_not_be_inserted':
            await disable_notification(conn, account_id, 'order_paid')

        # try to insert new event_notification record
        await conn.execute(
            """
            insert into event_notification(
                account_id, space_id, booking_id, organisation_id,
                event_name, event_type, event_status, is_read, is_deleted
            )
            select  $1
            ,       b.space_id
            ,       b.booking_id
            ,       b.organisation_id
            ,       'order_paid'::eventnames
            ,       'NOTIFICATION'::eventtypes
            ,       'EXPIRED'::eventstatuses
            ,       false
            ,       false
            from    booking b
            order   by random()
            limit   1;
            """,
            account_id,
        )

        notifications = await get_notifications(conn)
        assert len(notifications) == (
            1 if test_case == 'event_notification_can_be_inserted' else 0
        )


@pytest.mark.asyncio
class TestBeforeTaskQueueInsertTrigger:
    @pytest.mark.parametrize(
        'test_case',
        [
            'task_queue_can_be_inserted',
            'task_queue_can_not_be_inserted',
        ],
    )
    async def test_trigger(
        self,
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        account_id = account_protocol.account.account_id
        account_email = account_protocol.account.email

        await truncate_table(conn, 'task_queue')

        if test_case == 'task_queue_can_not_be_inserted':
            await disable_notification(
                conn, account_id, 'booking_request_expired_for_customer'
            )

        # try to insert new task_queue record
        await conn.execute(
            """
            insert into task_queue(event_name, payload)
            select  'booking_request_expired_for_customer'
            ,       jsonb_build_object('email', $1::varchar)
            """,
            account_email,
        )

        tasks = await get_tasks(conn)
        assert len(tasks) == (
            1 if test_case == 'task_queue_can_be_inserted' else 0
        )
