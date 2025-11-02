"""
backend.tests.inventory.test_resolvers
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.chat.types import ChatType, ChatMessageType
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.conftest import not_raises


@pytest.mark.asyncio
class TestGetChatQuery(GQLReadingMixin):
    GQL_FILE_PATH = ''

    @staticmethod
    async def _get_account(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                where   a.account_state = 'BOOKER'
                order by random ()
                limit   1;
                """
            )
        assert account is not None
        return AccountModel(**account)

    @staticmethod
    async def _get_space_id(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                order by random()
                limit   1;
                """
            )
            assert space_id
        return space_id

    @staticmethod
    async def _get_venue_id(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                join    organisation o on v.organisation_id = o.organisation_id
                order by random()
                limit   1;
                """
            )
            assert venue_id
        return venue_id

    @staticmethod
    async def _get_booking_id(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            booking_id = await conn.fetchval(
                """
                select  b.booking_id
                from    booking b
                join    "space" s on b.space_id = s.space_id
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                order by random()
                limit   1;
                """
            )
            assert booking_id
        return booking_id

    @pytest.mark.parametrize(
        (
            'is_space_chat,is_booking_chat,is_venue_chat,is_support_chat,'
            'expected_error,expected_chat_type'
        ),
        [
            # Space chat
            (
                True,
                False,
                False,
                False,
                not_raises(TypeError),
                ChatType.SPACE.value,
            ),
            # Venue chat
            (
                False,
                False,
                True,
                False,
                not_raises(TypeError),
                ChatType.VENUE.value,
            ),
            # Booking chat
            (
                False,
                True,
                False,
                False,
                not_raises(TypeError),
                ChatType.BOOKING.value,
            ),
            # Support chat
            (
                False,
                False,
                False,
                True,
                not_raises(TypeError),
                ChatType.SUPPORT.value,
            ),
        ],
    )
    async def test_get_chat(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        is_space_chat,
        is_booking_chat,
        is_venue_chat,
        is_support_chat,
        expected_error,
        expected_chat_type,
    ):
        account = await self._get_account(db_connected_protocol)

        req = ttftt_engine_context['req']
        req['account'] = account
        ttftt_engine_context['req'] = req

        if is_space_chat:
            space_id = await self._get_space_id(db_connected_protocol)
            self.GQL_FILE_PATH = 'tests/chat/queries/get_space_chat.gql'
            variables = {
                'space_id': space_id,
                'event_name': ChatMessageType.SPACE_VISIT_REQUESTED.value,
            }
        elif is_venue_chat:
            venue_id = await self._get_venue_id(db_connected_protocol)
            self.GQL_FILE_PATH = 'tests/chat/queries/get_venue_chat.gql'
            variables = {'venue_id': venue_id}
        elif is_booking_chat:
            booking_id = await self._get_booking_id(db_connected_protocol)
            self.GQL_FILE_PATH = 'tests/chat/queries/get_booking_chat.gql'
            variables = {'booking_id': booking_id}
        else:
            self.GQL_FILE_PATH = 'tests/chat/queries/get_booking_chat.gql'
            variables = {}

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )

        assert result.get('errors') is None
        assert result['data']['get_chat']
        chat = result['data']['get_chat']
        assert chat['chat_id']
        assert chat['chat_type'] == expected_chat_type
        assert chat['channel_id']
        assert chat['organisation_id'] is not None
        assert chat['customer_id']
        assert chat['entity_id'] is not None
        assert chat['is_deleted'] is not None
