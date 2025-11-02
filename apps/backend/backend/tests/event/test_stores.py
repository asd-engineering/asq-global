"""
backend.tests.event.test_stores
"""

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.account.models import AccountModel
from backend.apps.account.types import UserRoleStates
from backend.apps.event.extractors.protocols import (
    ExtractedEventNotificationIdProtocol,
    ExtractedEventNotificationIdsProtocol,
    ExtractedEmailWebhookDetailsProtocol,
)
from backend.apps.event.stores.all_notifications import AllNotifications
from backend.apps.event.stores.all_system_notifications import (
    AllSystemNotifications,
)
from backend.apps.event.stores.clear_all_notifications import (
    ClearAllNotifications,
)
from backend.apps.event.stores.day_overview import DayOverview
from backend.apps.event.stores.deleted_notification import DeletedNotification
from backend.apps.event.stores.listed_notifications import ListedNotifications
from backend.apps.event.stores.protocols import (
    EventNotificationsProtocol,
    EventNotificationProtocol,
    DayOverviewProtocol,
    TaskQueueProtocol,
    EventsProtocol,
)
from backend.apps.event.stores.updated_task_queue import UpdatedTaskQueue
from backend.apps.event.types import EventNames, EventStatuses, EventScopes
from backend.apps.event.validators.models import EmailWebhookBodyModel
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.tests.conftest import not_raises, truncate_table
from backend.utils.exceptions import RecordCreatingError


@pytest.mark.asyncio
class TestUpdatedTaskQueue:
    @staticmethod
    def _get_extracted_email_webhook_details_protocol(
        test_case, task_queue_id
    ):
        details = {
            'MessageID': '2c843a0c-9827-40e9-9fa2-fffdb174d19d',
            'Recipient': 'alex@asq.global',
            'DeliveredAt': '2022-11-23T15:39:58Z',
            'Details': 'smtp;250 2.0.0 OK 1669217998 y23-20020a814b17000000b003af7361749csi1922519ywa.170 - gsmtp',
            'Tag': '',
            'ServerID': 5562367,
            'Metadata': {'task_queue_id': task_queue_id},
            'RecordType': 'Delivery',
            'MessageStream': 'outbound',
        }

        if test_case == 'message_not_delivered':
            details['RecordType'] = 'Click'
        elif test_case == 'missing_delivery_date':
            details['DeliveredAt'] = None
        elif test_case == 'message_is_bounced':
            details['RecordType'] = 'Bounce'
            details['DeliveredAt'] = None
        elif test_case == 'has_no_task_id':
            details['Metadata']['task_queue_id'] = None
        elif test_case == 'message_is_opened':
            details['RecordType'] = 'Open'

        return ExtractedEmailWebhookDetailsProtocol(
            webhook_details=EmailWebhookBodyModel(**details)
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'has_no_task_id',
            'message_is_delivered',
            'missing_delivery_date',
            'message_not_delivered',
            'message_is_bounced',
            'message_is_opened',
        ],
    )
    async def test_updated_task_queue(
        self, db_protocol_rollback, test_case, web_app
    ):
        store = UpdatedTaskQueue()
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'task_queue')
        task_queue_id = await conn.fetchval(
            """
            insert into task_queue(event_name, payload)
            select  'order_paid'
            ,       '{}'::jsonb
            returning task_id;
            """
        )
        assert task_queue_id

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_email_webhook_details_protocol = (
            self._get_extracted_email_webhook_details_protocol(
                test_case, task_queue_id
            )
        )
        store.input(extracted_email_webhook_details_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, TaskQueueProtocol)
        assert result.is_updated == (test_case in ('message_is_delivered',))

        task = await conn.fetchrow(
            """
            select  *
            from    task_queue
            where   task_id = $1;
            """,
            task_queue_id,
        )
        assert task

        assert task['is_delivered'] == (test_case in ('message_is_delivered',))
        assert bool(task['message_id']) == (
            test_case not in ('has_no_task_id',)
        )
        assert task['is_bounced'] == (test_case in ('message_is_bounced',))
        assert task['is_opened'] == (test_case in ('message_is_opened',))


@pytest.mark.asyncio
class TestStoredNotifications:
    @staticmethod
    async def _add_notification(
        conn,
        account_id,
        venue_id,
        organisation_id,
        booking_id,
    ):
        record = await conn.fetchrow(
            """
            insert into event_notification(account_id, venue_id, organisation_id, booking_id, event_name,
            event_type, event_status)
            values ($1, $2, $3, $4, 'booking_expired', 'NOTIFICATION', 'EXPIRED')
            returning event_notification_id, account_id, is_deleted
            """,
            account_id,
            venue_id,
            organisation_id,
            booking_id,
        )
        return dict(record)

    @staticmethod
    async def _get_account(conn):
        account = await conn.fetchrow(
            """
            select  a.*, null as role_type, o.organisation_id
            from    account_organisation_role aor
            join    account a on aor.account_id = a.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    venue v on o.organisation_id = v.organisation_id
            where   a.account_state = 'VENDOR'
            order   by random()
            limit   1;
            """
        )
        assert account
        return AccountModel(**account)

    @staticmethod
    async def _get_venue_id(conn, account_id):
        venue_id = await conn.fetchval(
            """
        select  v.venue_id
        from    account_organisation_role aor
        join    organisation o on aor.organisation_id = o.organisation_id
        join    venue v on o.organisation_id = v.organisation_id
        where   aor.account_id = $1
        limit 1;
            """,
            account_id,
        )
        assert venue_id
        return venue_id

    @staticmethod
    async def _get_booking_id(conn):
        booking_id = await conn.fetchval(
            """
        select  b.booking_id
        from    booking b
        limit 1;
            """
        )
        assert booking_id
        return booking_id

    @pytest.mark.parametrize(
        'by_venue,expected_error',
        [
            (True, not_raises(RecordCreatingError)),
            (False, not_raises(RecordCreatingError)),
        ],
    )
    async def test_clear_all(
        self, db_protocol_rollback, by_venue, expected_error
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn)

        clear_all = ClearAllNotifications(request=req)

        clear_all.input(db_protocol_rollback)
        assert not clear_all.is_active()

        venue_id = await self._get_venue_id(conn, req['account'].account_id)
        if by_venue:
            venue_id_protocol = ExtractedVenueIdProtocol(venue_id=venue_id)
        else:
            venue_id_protocol = ExtractedVenueIdProtocol(venue_id=None)
        clear_all.input(venue_id_protocol)
        assert clear_all.is_active()

        booking_id = await self._get_booking_id(conn)
        await self._add_notification(
            conn,
            req['account'].account_id,
            venue_id,
            req['account'].organisation_id,
            booking_id,
        )

        with expected_error:
            result = await clear_all.output()
            assert isinstance(result, EventNotificationsProtocol)
            assert result.event_notifications
            assert result.event_notifications[0].is_deleted

    async def test_read_notifications(self, db_protocol_rollback):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn)

        store = ListedNotifications(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        venue_id = await self._get_venue_id(conn, req['account'].account_id)
        booking_id = await self._get_booking_id(conn)
        notification_record = await self._add_notification(
            conn,
            req['account'].account_id,
            venue_id,
            req['account'].organisation_id,
            booking_id,
        )
        event_notification_id = notification_record.get(
            'event_notification_id'
        )
        event_notification_ids_protocol = (
            ExtractedEventNotificationIdsProtocol(
                event_notification_ids=[event_notification_id]
            )
        )
        store.input(event_notification_ids_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, EventNotificationsProtocol)
        assert result.event_notifications


@pytest.mark.asyncio
class TestAllNotifications:
    @staticmethod
    async def _get_vendor_account(conn):
        account = await conn.fetchrow(
            """
            select  a.*
            ,       r.role_type
            ,       o.organisation_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    "role" r on aor.role_id = r.role_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    venue v on o.organisation_id = v.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            join    booking b on s.space_id = b.space_id
            where   a.account_state = 'VENDOR'::accountstates
            and     r.role_type = 'OWNER'::roletype
            order by random()
            limit   1;
            """
        )
        assert account
        return AccountModel(**account)

    @staticmethod
    async def _get_guest_account(conn):
        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            left join account_organisation_role aor on a.account_id = aor.account_id
            where   aor.account_id is null
            and     a.account_state = 'BOOKER'::accountstates
            order by random()
            limit   1;
            """
        )
        assert account
        return AccountModel(**account)

    @staticmethod
    async def _get_location_details(conn, account_id, organisation_id):
        details = await conn.fetchrow(
            """
            select  v.venue_id
            ,       s.space_id
            ,       b.booking_id
            from    venue v
            join    organisation o on v.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            join    booking b on s.space_id = b.space_id
            where   aor.account_id = $1
            and     aor.organisation_id = $2
            limit   1;
            """,
            account_id,
            organisation_id,
        )
        assert details
        return details

    @pytest.mark.parametrize(
        'test_case,expected_notifications',
        [
            ('global_notification_always_seen', 1),
            ('deleted_notification_not_seen', 0),
            ('global_notification_seen_if_no_organisation', 1),
            ('team_member_invitation_notification_not_seen', 1),
            ('booking_notification_is_seen_when_venue_selected', 2),
            (
                'booking_notification_is_not_seen_when_another_venue_selected',
                1,
            ),
            ('vendor_in_guest_mode', 1),
            ('can_not_see_notification_of_another_vendor', 0),
        ],
    )
    async def test_all_vendor_notifications(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_notifications,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        vendor_account = await self._get_vendor_account(conn)
        await truncate_table(conn, 'event_notification')
        account_id = vendor_account.account_id
        organisation_id = vendor_account.organisation_id

        if test_case == 'global_notification_seen_if_no_organisation':
            vendor_account.organisation_id = None
        elif test_case == 'vendor_in_guest_mode':
            vendor_account.account_state = UserRoleStates.BOOKER

        req['account'] = vendor_account

        store = AllNotifications(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        location_details = await self._get_location_details(
            conn, account_id, organisation_id
        )
        venue_id = location_details['venue_id']
        space_id = location_details['space_id']
        booking_id = location_details['booking_id']

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        store.input(extracted_venue_id_protocol)
        assert store.is_active()

        if test_case in (
            'global_notifications_always_seen',
            'booking_notification_is_not_seen_when_another_venue_selected',
        ):
            # add one venue to the organisation
            another_venue_id = await conn.fetchval(
                """
                update  venue v
                set     organisation_id = $1
                from    venue v2
                where   v.venue_id = v2.venue_id
                and     v2.organisation_id != $1
                returning v.venue_id;
                """,
                organisation_id,
            )
            extracted_venue_id_protocol = ExtractedVenueIdProtocol(
                venue_id=another_venue_id
            )
            store.input(extracted_venue_id_protocol)
            assert store.is_active()

        if test_case == 'can_not_see_notification_of_another_vendor':
            another_vendor_id = await conn.fetchval(
                """
                select  a.*
                ,       r.role_type
                ,       o.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    "role" r on aor.role_id = r.role_id
                join    organisation o on aor.organisation_id = o.organisation_id
                where   a.account_state = 'VENDOR'::accountstates
                and     r.role_type = 'OWNER'::roletype
                and     a.account_id != $1
                order by random()
                limit   1;
                """,
                account_id,
            )
            account_id = another_vendor_id

        # add `event_notification` records
        await conn.execute(
            """
            insert into event_notification(
                account_id, venue_id, space_id, organisation_id, booking_id, event_type, event_status, event_name,
                is_deleted
            )
            values
            (
                $1
            ,   null
            ,   null
            ,   $2::int
            ,   null
            ,   'ACTION'::eventtypes
            ,   'ACTIVE'::eventstatuses
            ,   'update_profile'::eventnames
            ,   $3
            )
            """,
            account_id,
            organisation_id,
            test_case == 'deleted_notification_not_seen',
        )

        if test_case == 'team_member_invitation_notification_not_seen':
            await conn.execute(
                """
                insert into event_notification(
                    account_id, venue_id, space_id, organisation_id, booking_id, event_type, event_status, event_name
                )
                values
                (
                    $1
                ,   null
                ,   null
                ,   $2::int
                ,   null
                ,   'SYSTEM'::eventtypes
                ,   'EXPIRED'::eventstatuses
                ,   'team_membership_invitation'::eventnames
                )
                """,
                account_id,
                organisation_id,
            )
        elif test_case in (
            'booking_notification_is_seen_when_venue_selected',
            'booking_notification_is_not_seen_when_another_venue_selected',
            'vendor_in_guest_mode',
        ):
            await conn.execute(
                """
                insert into event_notification(
                    account_id, venue_id, space_id, organisation_id, booking_id, event_type, event_status, event_name
                )
                values
                (
                    $1
                ,   $2
                ,   $3
                ,   $4
                ,   $5
                ,   'NOTIFICATION'::eventtypes
                ,   'EXPIRED'::eventstatuses
                ,   'booking_expired'::eventnames
                )
                """,
                account_id,
                venue_id,
                space_id,
                organisation_id
                if test_case != 'vendor_in_guest_mode'
                else None,
                booking_id,
            )

        result = await store.output()
        assert isinstance(result, EventNotificationsProtocol)
        assert len(result.event_notifications) == expected_notifications

    @pytest.mark.parametrize(
        'test_case,expected_notifications',
        [
            ('can_see_notification', 1),
            ('can_not_see_deleted_notification', 0),
            ('can_not_see_vendor_notification', 1),
            ('can_not_see_notification_of_other_user', 0),
        ],
    )
    async def test_all_guest_notifications(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_notifications,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        guest_account = await self._get_guest_account(conn)
        await truncate_table(conn, 'event_notification')
        account_id = guest_account.account_id

        req['account'] = guest_account

        store = AllNotifications(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(venue_id=None)
        store.input(extracted_venue_id_protocol)
        assert store.is_active()

        if test_case == 'can_not_see_notification_of_other_user':
            another_guest_account_id = await conn.fetchval(
                """
                select  a.*
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                and     a.account_state = 'BOOKER'::accountstates
                and     a.account_id != $1
                order by random()
                limit   1;
                """,
                account_id,
            )
            account_id = another_guest_account_id

        # add `event_notification` records
        await conn.execute(
            """
            insert into event_notification(
                account_id, venue_id, space_id, organisation_id, booking_id, event_type, event_status, event_name,
                is_deleted
            )
            values
            (
                $1
            ,   null
            ,   null
            ,   null
            ,   null
            ,   'NOTIFICATION'::eventtypes
            ,   'EXPIRED'::eventstatuses
            ,   'booking_expired'::eventnames
            ,   $2
            )
            """,
            account_id,
            test_case == 'can_not_see_deleted_notification',
        )

        if test_case == 'can_not_see_vendor_notification':
            await conn.execute(
                """
                insert into event_notification(
                    account_id, venue_id, space_id, organisation_id, booking_id, event_type, event_status, event_name
                )
                values
                (
                    $1
                ,   null
                ,   null
                ,   null
                ,   null
                ,   'ACTION'::eventtypes
                ,   'ACTIVE'::eventstatuses
                ,   'space_activated'::eventnames
                )
                """,
                account_id,
            )

        result = await store.output()
        assert isinstance(result, EventNotificationsProtocol)
        assert len(result.event_notifications) == expected_notifications


@pytest.mark.asyncio
class TestDeletedNotification:
    @staticmethod
    async def _get_account(conn):
        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            left join account_organisation_role aor on a.account_id = aor.account_id
            where   aor.account_id is null
            and     a.account_state = 'BOOKER'::accountstates
            order by random()
            limit   1;
            """
        )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'is_already_deleted',
        [
            # Notification is not deleted yet
            False,
            # Notification is already deleted
            True,
        ],
    )
    async def test_deleted_notification(
        self, db_protocol_rollback, is_already_deleted
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn)

        store = DeletedNotification(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        account_id = req['account'].account_id

        # add a notification for the user
        event_notification_id = await conn.fetchval(
            """
            insert into event_notification(account_id, event_type, event_status, event_name, is_deleted)
            select  $1, 'NOTIFICATION', 'ACTIVE', 'direct_booking_created', $2
            returning event_notification_id;
            """,
            account_id,
            is_already_deleted,
        )
        assert event_notification_id

        extracted_notification_id_protocol = (
            ExtractedEventNotificationIdProtocol(
                event_notification_id=event_notification_id
            )
        )
        store.input(extracted_notification_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, EventNotificationProtocol)
        assert bool(result.event_notification) != is_already_deleted

        if not is_already_deleted:
            assert (
                result.event_notification.event_status == EventStatuses.EXPIRED
            )


@pytest.mark.asyncio
class TestDayOverview:
    @staticmethod
    async def _get_account_venue_booking_ids(conn):
        ids = await conn.fetchrow(
            """
            select  a.account_id, v.venue_id, b.booking_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    role r on aor.role_id = r.role_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    venue v on o.organisation_id = v.organisation_id
            join    space s on v.venue_id = s.venue_id
            join    booking b on s.space_id = b.space_id
            where   r.role_type = 'OWNER'
            order by random()
            limit   1;
            """,
        )
        assert ids
        return ids

    @staticmethod
    async def _add_notification(conn, account_id, venue_id, booking_id):
        await conn.fetchrow(
            '''
            update booking b
            set booking_start = now()
            ,   booking_status = 'PAID'::bookingstatuses
            where b.booking_id = $1
            returning b.*
            ''',
            booking_id,
        )

        record = await conn.fetchrow(
            """
            insert into event_notification(account_id, venue_id, booking_id, event_name, event_type, event_status)
            values ($1, $2, $3, 'day_overview', 'NOTIFICATION', 'EXPIRED')
            returning event_notification_id
            """,
            account_id,
            venue_id,
            booking_id,
        )
        return dict(record)

    async def test_get_day_overview(
        self,
        db_protocol_rollback,
    ):
        conn = db_protocol_rollback.connection

        (
            account_id,
            venue_id,
            booking_id,
        ) = await self._get_account_venue_booking_ids(conn)

        notification = await self._add_notification(
            conn, account_id, venue_id, booking_id
        )
        assert notification

        day_overview = DayOverview()

        day_overview.input(db_protocol_rollback)
        assert not day_overview.is_active()

        venue_id_protocol = ExtractedVenueIdProtocol(venue_id=venue_id)
        day_overview.input(venue_id_protocol)
        assert day_overview.is_active()

        result = await day_overview.output()
        assert isinstance(result, DayOverviewProtocol)
        assert result.bookings


@pytest.mark.asyncio
class TestRefundAndCancelledNotificationDuplication:
    """
    https://asq.atlassian.net/browse/WM-1808
    """

    @staticmethod
    async def _get_booking_id(conn):
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    account a on aor.account_id = a.account_id
            where   b.booking_status = 'PAID'::bookingstatuses
            and     o.order_status = 'PAID'::orderstatuses
            and     o.order_state = 'PAID'::orderstates
            and     r.role_type = 'OWNER'::roletype
            and     b.is_afterpay_requested is false
            order by random()
            limit   1;
            """
        )
        assert booking_id
        return booking_id

    @staticmethod
    async def _cancel_booking(conn, booking_id):
        order = await conn.fetchrow(
            """
            with updated_booking as (
                update      booking b
                set         booking_status = 'CANCELLED'::bookingstatuses
                where       b.booking_id = $1
                returning   b.*
            ),
            updated_order_item as (
                update      order_item oi
                set         order_item_status = 'CANCELLED'::orderitemstatuses
                ,           refund_id= '597riafhskdfhvzk'
                where       oi.booking_id = $1
            )
            update      "order" o
            set         order_status = 'REFUNDED'::orderstatuses
            ,           order_state = 'CLOSED_BY_CUSTOMER'::orderstates
            ,           refunded_total = o.total_paid
            ,           ts_order_dispute_dl = now()
            ,           ts_order_cancellation_dl = now() + interval '1 hour'
            where       o.booking_id = $1
            returning   o.*;
            """,
            booking_id,
        )
        assert order['order_status'] == OrderStatusTypes.REFUNDED.value
        assert order['order_state'] == OrderStateTypes.CLOSED_BY_CUSTOMER.value

    async def test_notifications_are_not_duplicated(
        self, db_protocol_rollback
    ):
        conn = db_protocol_rollback.connection

        # truncate the `event_notification` table
        await truncate_table(conn, 'event_notification')

        # get random paid booking
        booking_id = await self._get_booking_id(conn)

        # cancel the booking with related order and items
        await self._cancel_booking(conn, booking_id)

        # cancel the booking again to simulate the Mollie webhook refund call
        await self._cancel_booking(conn, booking_id)

        # check the notifications for refund and cancellation appear only once

        # check the refund notification for the booker
        customer_id = await conn.fetchval(
            """
            select  a.account_id
            from    booking b
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    account a on rba.account_id = a.account_id
            where   b.booking_id = $1;
            """,
            booking_id,
        )
        assert customer_id

        customer_notifications = await conn.fetch(
            """
            select * from event_notification where account_id = $1;
            """,
            customer_id,
        )
        assert len(customer_notifications) == 1
        assert (
            customer_notifications[0]['event_name']
            == EventNames.BOOKING_REFUNDED.value
        )

        # check the cancellation notification for the host
        vendor_id = await conn.fetchval(
            """
            select  a.account_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    booking b on o.organisation_id = b.organisation_id
            join    "role" r on aor.role_id = r.role_id
            where   b.booking_id = $1 and r.role_type = 'OWNER'::roletype;
            """,
            booking_id,
        )
        assert vendor_id

        host_notifications = await conn.fetch(
            """
            select * from event_notification where account_id = $1;
            """,
            vendor_id,
        )
        assert len(host_notifications) == 1
        assert (
            host_notifications[0]['event_name']
            == EventNames.BOOKING_CANCELED_BY_CUSTOMER_WITH_REFUND.value
        )


@pytest.mark.asyncio
class TestAllSystemNotifications:
    async def test_all_system_notifications(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        store = AllSystemNotifications()

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, EventsProtocol)
        assert result.events
        for event in result.events:
            assert event.event_name in EventNames.__members__.values()
            assert event.event_scope in EventScopes.__members__.values()
