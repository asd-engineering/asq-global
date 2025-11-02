"""
backend.tests.admin.test_listeners
"""

import json

import pytest

from backend.apps.admin.listeners.admin_changed import listen_admin_changed
from backend.apps.admin.listeners.blacklist_updated import (
    listen_blacklist_updated,
    listen_blacklist_deleted,
)
from backend.apps.admin.listeners.booking_status_updated import (
    listen_booking_status_updated,
)
from backend.apps.booking.types import BookingTypes, BookingStatusTypes
from backend.apps.event.types import EventNames
from backend.apps.order.types import OrderStateTypes
from backend.main import settings

TEST_EMAIL_TOKEN = 'asdfghjkl'


@pytest.mark.asyncio
class TestListeners:
    @pytest.mark.parametrize(
        'test_case',
        [
            'add_admin',
            'remove_admin',
            'has_no_account_id',
            'has_no_chat_user_id',
            'has_no_support_chats',
        ],
    )
    async def test_listen_admin_changed(
        self,
        test_case,
        db_protocol_rollback,  # conftest fixture
        mocked_chat_client,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        event_name = (
            EventNames.ADMIN_ADDED
            if test_case != 'remove_admin'
            else EventNames.ADMIN_REMOVED
        )
        chat_user_id = '40df5b19-798e-490c-897d-f4d6d6f50e05'

        payload = json.dumps(
            {
                'account_id': 1 if test_case != 'has_no_account_id' else None,
                'chat_user_id': chat_user_id
                if test_case != 'has_no_chat_user_id'
                else None,
                'support_chat_ids': [
                    {
                        'channel_id': '147i2wgkslfjs',
                    },
                    {
                        'channel_id': '1947risfhgsn',
                    },
                ]
                if test_case != 'has_no_support_chats'
                else [],
            }
        )

        result = await listen_admin_changed(
            conn=conn,
            pid=1234,
            channel=event_name,
            payload=payload,
        )

        if test_case in (
            'has_no_account_id',
            'has_no_chat_user_id',
            'has_no_support_chats',
        ):
            assert not result
        else:
            assert result['member_id'] == chat_user_id
            assert bool(result.get('is_member_added')) == (
                test_case == 'add_admin'
            )
            assert bool(result.get('is_member_removed')) == (
                test_case == 'remove_admin'
            )

    @pytest.mark.parametrize(
        'test_case',
        [
            'blacklist_updated',
            'no_payload',
        ],
    )
    async def test_listen_blacklist_updated(
        self,
        test_case,
        db_protocol_rollback,  # conftest fixture
        blacklist_state,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        # clean blacklist state
        blacklist_state._emails = set()
        blacklist_state._ip_addresses = set()

        # check blacklist state is empty
        assert not blacklist_state.emails
        assert not blacklist_state.ip_addresses

        email = 'test@asq.global'
        ip_address = '0.0.0.0'

        payload = (
            {
                'email': email,
                'ip_address': ip_address,
            }
            if test_case == 'blacklist_updated'
            else {}
        )
        payload = json.dumps(payload)

        await listen_blacklist_updated(
            conn=conn,
            pid=1234,
            channel='blacklist_updated',
            payload=payload,
        )

        if test_case == 'blacklist_updated':
            # check blacklist state has blacklisted email and ip address
            assert email in blacklist_state.emails
            assert ip_address in blacklist_state.ip_addresses
        else:
            # check blacklist state is empty
            assert not blacklist_state.emails
            assert not blacklist_state.ip_addresses

    @pytest.mark.parametrize(
        'test_case',
        [
            'blacklist_deleted',
            'invalid_key',
            'no_payload',
        ],
    )
    async def test_listen_blacklist_deleted(
        self,
        test_case,
        db_protocol_rollback,  # conftest fixture
        blacklist_state,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        # clean blacklist state
        blacklist_state._emails = set()
        blacklist_state._ip_addresses = set()

        # check blacklist state is empty
        assert not blacklist_state.emails
        assert not blacklist_state.ip_addresses

        email = 'test@asq.global'
        ip_address = '0.0.0.0'

        # add email and ip address to blacklist state
        blacklist_state._emails.add(email)
        blacklist_state._ip_addresses.add(ip_address)

        payload = (
            {
                'email': email
                if test_case != 'invalid_key'
                else 'invalid@asq.global',
                'ip_address': ip_address,
            }
            if test_case == 'blacklist_deleted'
            else {}
        )
        payload = json.dumps(payload)

        await listen_blacklist_deleted(
            conn=conn,
            pid=1234,
            channel='blacklist_deleted',
            payload=payload,
        )

        if test_case in ('no_payload', 'invalid_key'):
            # check blacklist state has blacklisted email and ip address
            assert email in blacklist_state.emails
            assert ip_address in blacklist_state.ip_addresses
        else:
            # check blacklist state is empty
            assert not blacklist_state.emails
            assert not blacklist_state.ip_addresses

    @pytest.mark.parametrize(
        'test_case',
        [
            'direct_booking_paid',
            'booking_request_paid',
            'booking_request_approved',
            'no_payload',
        ],
    )
    async def test_listen_booking_status_updated(
        self,
        test_case,
        db_protocol_rollback,  # conftest fixture
        mocked_slack_client,  # conftest fixture
        global_subscription_state,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        settings.MOCK_ZAPIER_RESPONSE = True

        booking_id = await conn.fetchval(
            """
            select booking_id from booking where booking_status <> 'PAID'::bookingstatuses order by random() limit 1;
            """
        )
        assert booking_id
        assert (
            global_subscription_state.bookings[booking_id]['booking_status']
            != BookingStatusTypes.PAID.value
        )

        payload = {
            'booking_type': BookingTypes.DIRECT.value,
            'booking_status': BookingStatusTypes.PAID.value,
            'order': {'order_state': OrderStateTypes.PAID.value},
            'booker_name': 'Test User',
            'space_name': 'Test Space',
            'booking_id': booking_id,
            'booking_start': '16:00',
            'booking_end': '17:00',
            'booking_date': '01-01-1970',
            'order_total': '100.00',
        }

        if test_case == 'no_payload':
            payload = {}
        elif test_case == 'booking_request_paid':
            payload['booking_type'] = BookingTypes.REQUEST.value
        elif test_case == 'booking_request_approved':
            payload['booking_type'] = BookingTypes.REQUEST.value
            payload['booking_status'] = BookingStatusTypes.PENDING.value
            payload['order'][
                'order_state'
            ] = OrderStateTypes.PAYMENT_PENDING.value

        payload = json.dumps(payload)

        await listen_booking_status_updated(
            conn=conn,
            pid=1234,
            channel='booking_status_updated',
            payload=payload,
        )

        if test_case in ('direct_booking_paid', 'booking_request_paid'):
            assert (
                global_subscription_state.bookings[booking_id][
                    'booking_status'
                ]
                == BookingStatusTypes.PAID.value
            )
        elif test_case == 'booking_request_approved':
            assert (
                global_subscription_state.bookings[booking_id][
                    'booking_status'
                ]
                == BookingStatusTypes.PENDING.value
            )
        else:
            assert (
                global_subscription_state.bookings[booking_id][
                    'booking_status'
                ]
                != BookingStatusTypes.PAID.value
            )
