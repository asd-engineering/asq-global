"""
backend.tests.analytics.test_stores
"""

import pytest

from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.analytics.stores.analytics_webhook import AnalyticsWebhook
from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.calendar.models import CalendarModel
from backend.apps.calendar.stores.protocols import CalendarProtocol
from backend.apps.chat.extractors.protocols import (
    ExtractedChatEventNameProtocol,
)
from backend.apps.chat.models import ChatModel
from backend.apps.chat.stores.protocols import ChatProtocol
from backend.apps.chat.types import ChatMessageType, ChatType
from backend.apps.order.models import OrderModel
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order_item.models import OrderItemModel
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.apps.organisation.models import OrganisationModel
from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.apps.venue.models import VenueModel
from backend.apps.venue.stores.protocols import VenueProtocol
from backend.main import settings


@pytest.mark.asyncio
class TestAnalyticsWebhook:
    @staticmethod
    def _get_extracted_chat_event_name_protocol(test_case):
        event_name = ChatMessageType.SPACE_VISIT_REQUESTED

        if test_case == 'wrong_chat_event_name':
            event_name = ChatMessageType.DISPUTE
        elif test_case == 'missing_chat_event_name':
            event_name = None

        return ExtractedChatEventNameProtocol(event_name=event_name)

    @staticmethod
    def _get_chat_protocol(test_case):
        chat = ChatModel.model_validate(
            {
                'chat_id': 1,
                'chat_type': ChatType.SPACE
                if test_case != 'not_a_space_chat_created'
                else ChatType.VENUE,
                'channel_id': '123345',
                'organisation_id': 1,
                'customer_id': 1,
                'entity_id': 1,
            }
        )

        if test_case == 'no_chat_created':
            chat = None

        return ChatProtocol(chat_record=chat)

    @staticmethod
    async def _get_space_protocol(conn, test_case):
        if test_case == 'no_space_created':
            space = None
        else:
            space = await conn.fetchrow(
                """
                select  s.*
                ,       v.venue_name
                ,       o.organisation_name
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                where   s.is_active = true
                order by random()
                limit   1;
                """
            )
            assert space
            space = SpaceModel(**space)
            if test_case == 'space_deleted':
                space.is_deleted = True

        return SpaceProtocol(space=space)

    @staticmethod
    async def _get_organisation_protocol(conn, test_case):
        if test_case == 'no_organisation_created':
            organisation = None
        else:
            organisation = await conn.fetchrow(
                """
                select  o.*
                from    organisation o
                order by random()
                limit   1;
                """
            )
            assert organisation
            organisation = OrganisationModel(**organisation)

        return OrganisationProtocol(organisation=organisation)

    @staticmethod
    async def _get_venue_protocol(conn, test_case):
        if test_case == 'no_venue_created':
            venue = None
        else:
            venue = await conn.fetchrow(
                """
                select  v.*
                ,       o.organisation_name
                from    venue v
                join    organisation o on v.organisation_id = o.organisation_id
                order by random()
                limit   1;
                """
            )
            assert venue
            venue = dict(venue)
            venue['working_time'] = []
            venue['venue_images'] = []
            venue = VenueModel(**venue)

        if test_case == 'venue_deleted':
            venue.is_deleted = True

        return VenueProtocol(venue=venue)

    @staticmethod
    async def _get_calendar_protocol(conn, test_case):
        if test_case == 'no_space_calendar_synchronized':
            calendar = None
        else:
            fields = {
                'calendar_id': '123',
                'profile_id': '123',
                'profile_name': 'Profile name',
                'calendar_name': 'Calendar name',
                'calendar_deleted': False,
                'space_name': 'Space name',
            }
            calendar = CalendarModel(**fields)

        return CalendarProtocol(calendar=calendar)

    @staticmethod
    async def _get_booking_protocol(conn):
        booking = await conn.fetchrow(
            """
            select  b.*
            ,       s.internal_name as space_name
            ,       v.venue_name
            ,       to_char(b.booking_start at time zone get_timezone(), 'DD-MM-YYYY') as booking_date_as_string
            ,       to_char(b.booking_start at time zone get_timezone(), 'HH24:MI') as booking_start_as_string
            ,       to_char(b.booking_end at time zone get_timezone(), 'HH24:MI') as booking_end_as_string
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            order by random()
            limit   1;
            """
        )
        assert booking
        booking = BookingModel(**booking)

        return BookingProtocol(booking=booking)

    @staticmethod
    async def _get_order_protocol(conn, booking_id):
        order = await conn.fetchrow(
            """
            select  o.*
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            where   b.booking_id = $1;
            """,
            booking_id,
        )
        assert order
        order = OrderModel(**order)

        return OrderProtocol(order=order)

    @staticmethod
    async def _get_order_items_protocol(conn, booking_id):
        order_items = await conn.fetch(
            """
            select  oi.*
            from    order_item oi
            join    booking b on oi.booking_id = b.booking_id
            where   b.booking_id = $1;
            """,
            booking_id,
        )
        assert order_items
        order_items = [OrderItemModel(**item) for item in order_items]

        return OrderItemsProtocol(order_items=order_items)

    @pytest.mark.parametrize(
        'test_case',
        [
            'all_ok',
            'wrong_chat_event_name',
            'missing_chat_event_name',
            'not_a_space_chat_created',
            'no_chat_created',
            'no_authenticated_user',
            'organisation_created',
            'no_organisation_created',
            'account_registered',
            'no_account_registered',
            'venue_created',
            'venue_deleted',
            'no_venue_created',
            'space_created',
            'space_deleted',
            'no_space_created',
            'space_calendar_synchronized',
            'no_space_calendar_synchronized',
            'draft_booking_created',
        ],
    )
    async def test_analytics_webhook(  # noqa: C901
        self,
        test_case,
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        settings.MOCK_ZAPIER_RESPONSE = True
        mocked_aiohttp_request['account'] = (
            account_protocol.account
            if test_case != 'no_authenticated_user'
            else None
        )

        store = AnalyticsWebhook(request=mocked_aiohttp_request)

        if test_case in (
            'all_ok',
            'wrong_chat_event_name',
            'missing_chat_event_name',
            'not_a_space_chat_created',
            'no_chat_created',
            'no_authenticated_user',
        ):
            extracted_chat_event_name_protocol = (
                self._get_extracted_chat_event_name_protocol(test_case)
            )
            store.input(extracted_chat_event_name_protocol)
            assert not store.is_active()

            chat_protocol = self._get_chat_protocol(test_case)
            store.input(chat_protocol)
            assert not store.is_active()

            space_protocol = await self._get_space_protocol(conn, test_case)
            store.input(space_protocol)
            assert store.is_active()
        elif test_case in (
            'organisation_created',
            'no_organisation_created',
        ):
            organisation_protocol = await self._get_organisation_protocol(
                conn, test_case
            )
            store.input(organisation_protocol)
            assert store.is_active()
        elif test_case in (
            'account_registered',
            'no_account_registered',
        ):
            account_protocol.account.is_created = True

            store.input(
                account_protocol
                if test_case == 'account_registered'
                else AccountProtocol(account=None)
            )
            assert store.is_active()
        elif test_case in (
            'venue_created',
            'venue_deleted',
            'no_venue_created',
        ):
            venue_protocol = await self._get_venue_protocol(conn, test_case)
            store.input(venue_protocol)
            assert store.is_active()
        elif test_case == 'draft_booking_created':
            booking_protocol = await self._get_booking_protocol(conn)
            store.input(booking_protocol)
            assert not store.is_active()
            booking_id = booking_protocol.booking.booking_id
            order_protocol = await self._get_order_protocol(conn, booking_id)
            store.input(order_protocol)
            assert not store.is_active()
            order_items_protocol = await self._get_order_items_protocol(
                conn, booking_id
            )
            store.input(order_items_protocol)
            assert store.is_active()
        elif test_case in (
            'space_created',
            'space_deleted',
            'no_space_created',
        ):
            space_protocol = await self._get_space_protocol(conn, test_case)
            store.input(space_protocol)
            assert store.is_active()
        elif test_case in (
            'space_calendar_synchronized',
            'no_space_calendar_synchronized',
        ):
            calendar_protocol = await self._get_calendar_protocol(
                conn, test_case
            )
            store.input(calendar_protocol)
            assert store.is_active()

        result = await store.output()

        assert isinstance(result, AnalyticsWebhookProtocol)

        if test_case in (
            'all_ok',
            'organisation_created',
            'account_registered',
            'venue_created',
            'venue_deleted',
            'space_created',
            'space_deleted',
            'space_calendar_synchronized',
            'draft_booking_created',
        ):
            assert result.analytics_data
            assert result.analytics_data['status'] == 'success'
            assert result.analytics_data['request_id']
            assert result.analytics_data['user']
            assert result.analytics_data['event_type']
            assert result.analytics_data['request']

            if test_case in ('space_created', 'space_deleted', 'all_ok'):
                if test_case in ('space_created', 'space_deleted'):
                    assert result.analytics_data['event_type'] == test_case

                assert result.analytics_data['space']
                assert result.analytics_data['space']['space_url']
                assert result.analytics_data['space']['venue_name']
                assert result.analytics_data['space']['organisation_name']
            elif test_case in ('venue_created', 'venue_deleted'):
                assert result.analytics_data['event_type'] == test_case
                assert result.analytics_data['venue']
                assert result.analytics_data['venue']['organisation_name']
                assert result.analytics_data['venue']['venue_url']
            elif test_case == 'organisation_created':
                assert result.analytics_data['event_type'] == test_case
                assert result.analytics_data['organisation']
            elif test_case == 'space_calendar_synchronized':
                assert result.analytics_data['event_type'] == test_case
                assert result.analytics_data['calendar']['calendar_name']
                assert result.analytics_data['calendar']['profile_name']
                assert result.analytics_data['calendar']['space_name']
            elif test_case == 'draft_booking_created':
                assert result.analytics_data['event_type'] == test_case
                assert result.analytics_data['booking']
                assert result.analytics_data['booking']['booking_date']
                assert result.analytics_data['booking']['booking_start']
                assert result.analytics_data['booking']['booking_end']
                assert result.analytics_data['booking']['space_name']
                assert result.analytics_data['booking']['venue_name']
        else:
            assert not result.analytics_data['event_type']
