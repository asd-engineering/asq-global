"""
backend.tests.chat.test_stores
"""

import enum

import pytest
from aiohttp.test_utils import make_mocked_request
from buildpg import Func, V
from buildpg.clauses import Select, Where, From

from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import (
    AccountProtocol,
    AccountsProtocol,
)
from backend.apps.account.types import UserRoleStates
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
    ExtractedBookingUpdateFieldsProtocol,
)
from backend.apps.booking.validators.models import BookingUpdateModel
from backend.apps.booking.validators.protocols import (
    AllowedDisputeOpeningProtocol,
)
from backend.apps.booking_account.stores.protocols import (
    BookingAccountProtocol,
)
from backend.apps.chat.extractors.extracted_chat_event_name import (
    ExtractedChatEventNameProtocol,
)
from backend.apps.chat.models import ChatModel
from backend.apps.chat.stores.chat_message_sending import ChatMessage
from backend.apps.chat.stores.created_chat import CreatedChat
from backend.apps.chat.stores.created_chat_tokens import CreatedChatTokens
from backend.apps.chat.stores.prepared_booking_dispute_message import (
    PreparedBookingDisputeMessage,
)
from backend.apps.chat.stores.prepared_space_visit_message import (
    PreparedSpaceVisitMessage,
)
from backend.apps.chat.stores.protocols import (
    SyncedChatPartiesProtocol,
    ChatProtocol,
    ChatMessageProtocol,
    CreatedChatTokensProtocol,
    UpdatedChatParticipantsProtocol,
)
from backend.apps.chat.stores.specific_chat import SpecificBookingChat
from backend.apps.chat.stores.sync_chat_parties import ChatPartiesSynchronizer
from backend.apps.chat.stores.updated_chat_participants import (
    UpdatedChatParticipants,
)
from backend.apps.chat.types import ChatType, ChatMessageType
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.team.stores.protocols import (
    CreatedTeamMemberAccountsProtocol,
)
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.tests.conftest import not_raises, truncate_table
from backend.utils.exceptions import ConflictStateError


class CreatedChatTestCase(enum.Enum):
    SPACE_CHAT_FOR_BOOKER = enum.auto()
    SPACE_CHAT_FOR_VENDOR = enum.auto()
    VENUE_CHAT_FOR_BOOKER = enum.auto()
    VENUE_CHAT_FOR_VENDOR = enum.auto()
    BOOKING_CHAT_FOR_BOOKER = enum.auto()
    BOOKING_CHAT_FOR_BOOKER_CHAT_ALREADY_EXISTS = enum.auto()
    BOOKING_CHAT_FOR_VENDOR = enum.auto()
    SUPPORT_CHAT_BOOKER = enum.auto()
    SUPPORT_CHAT_VENDOR = enum.auto()
    # TODO: Add test cases for booking payer and team members


@pytest.mark.asyncio
class TestCreatedChat:
    @staticmethod
    async def _get_account(conn, account_state):
        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            where   a.account_state = $1::accountstates
            order by random()
            limit   1;
            """,
            account_state.value,
        )
        assert account
        return AccountModel(**account)

    @staticmethod
    async def _get_extracted_space_id_protocol(conn, test_case):
        if test_case not in (
            CreatedChatTestCase.SPACE_CHAT_FOR_BOOKER,
            CreatedChatTestCase.SPACE_CHAT_FOR_VENDOR,
        ):
            return ExtractedSpaceIdProtocol(space_id=None)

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
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @staticmethod
    async def _get_extracted_venue_id_protocol(conn, test_case):
        if test_case not in (
            CreatedChatTestCase.VENUE_CHAT_FOR_BOOKER,
            CreatedChatTestCase.VENUE_CHAT_FOR_VENDOR,
        ):
            return ExtractedVenueIdProtocol(venue_id=None)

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
        return ExtractedVenueIdProtocol(venue_id=venue_id)

    @staticmethod
    async def _get_extracted_booking_id_protocol(conn, test_case):
        if test_case not in (
            CreatedChatTestCase.BOOKING_CHAT_FOR_BOOKER,
            CreatedChatTestCase.BOOKING_CHAT_FOR_BOOKER_CHAT_ALREADY_EXISTS,
            CreatedChatTestCase.BOOKING_CHAT_FOR_VENDOR,
        ):
            return ExtractedBookingIdProtocol(booking_id=None)

        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            join    organisation org on v.organisation_id = org.organisation_id
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            order by random()
            limit   1;
            """
        )
        assert booking_id
        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @staticmethod
    async def _get_sync_chat_protocol(
        db_protocol_rollback,
        account,
        space_id=None,
        booking_id=None,
        venue_id=None,
    ):
        account_id = account.account_id

        if any([space_id, booking_id, venue_id]):
            conn = db_protocol_rollback.connection
            if booking_id:
                organisation_id = Func(
                    'get_booking_organisation_id', booking_id
                )
            elif space_id:
                organisation_id = Func('get_space_organisation_id', space_id)
            else:
                organisation_id = (
                    Select(V('organisation_id'))
                    + From(V('venue'))
                    + Where(V('venue_id') == venue_id)
                )

            where_clause = V('true')

            organisation_user_ids = await conn.fetch_b(
                """
                select  a.account_id
                from    account a
                left join    account_organisation_role aor on aor.account_id = a.account_id
                left join    organisation o on aor.organisation_id = o.organisation_id
                left join    "role" r on r.role_id = aor.role_id
                where   o.organisation_id = (:organisation_id)
                and     :where;
                """,
                organisation_id=organisation_id,
                where=where_clause,
            )
            assert organisation_user_ids
            user_ids = [
                str(user.get('account_id', ''))
                for user in organisation_user_ids
            ]
            user_ids.append(str(account_id))
        else:
            user_ids = [str(account_id)]
        return SyncedChatPartiesProtocol(user_ids=user_ids, are_synced=True)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (CreatedChatTestCase.SPACE_CHAT_FOR_BOOKER, not_raises(Exception)),
            (
                CreatedChatTestCase.SPACE_CHAT_FOR_VENDOR,
                pytest.raises(ConflictStateError),
            ),
            (
                CreatedChatTestCase.BOOKING_CHAT_FOR_BOOKER,
                not_raises(Exception),
            ),
            (
                CreatedChatTestCase.BOOKING_CHAT_FOR_BOOKER_CHAT_ALREADY_EXISTS,
                not_raises(Exception),
            ),
            (
                CreatedChatTestCase.BOOKING_CHAT_FOR_VENDOR,
                not_raises(Exception),
            ),
            (CreatedChatTestCase.VENUE_CHAT_FOR_BOOKER, not_raises(Exception)),
            (
                CreatedChatTestCase.VENUE_CHAT_FOR_VENDOR,
                pytest.raises(ConflictStateError),
            ),
            (CreatedChatTestCase.SUPPORT_CHAT_BOOKER, not_raises(Exception)),
            (CreatedChatTestCase.SUPPORT_CHAT_VENDOR, not_raises(Exception)),
        ],
    )
    async def test_created_chat(
        self,
        mocked_chat_client,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        await truncate_table(conn, 'chat')

        chat_type_mapping = {
            CreatedChatTestCase.SPACE_CHAT_FOR_BOOKER: ChatType.SPACE,
            CreatedChatTestCase.SPACE_CHAT_FOR_VENDOR: ChatType.SPACE,
            CreatedChatTestCase.BOOKING_CHAT_FOR_BOOKER: ChatType.BOOKING,
            CreatedChatTestCase.BOOKING_CHAT_FOR_BOOKER_CHAT_ALREADY_EXISTS: ChatType.BOOKING,
            CreatedChatTestCase.BOOKING_CHAT_FOR_VENDOR: ChatType.BOOKING,
            CreatedChatTestCase.VENUE_CHAT_FOR_BOOKER: ChatType.VENUE,
            CreatedChatTestCase.VENUE_CHAT_FOR_VENDOR: ChatType.VENUE,
            CreatedChatTestCase.SUPPORT_CHAT_BOOKER: ChatType.SUPPORT,
            CreatedChatTestCase.SUPPORT_CHAT_VENDOR: ChatType.SUPPORT,
        }
        expected_chat_type = chat_type_mapping.get(test_case)

        user_role_mapping = {
            CreatedChatTestCase.SPACE_CHAT_FOR_BOOKER: UserRoleStates.BOOKER,
            CreatedChatTestCase.SPACE_CHAT_FOR_VENDOR: UserRoleStates.VENDOR,
            CreatedChatTestCase.BOOKING_CHAT_FOR_BOOKER: UserRoleStates.BOOKER,
            CreatedChatTestCase.BOOKING_CHAT_FOR_BOOKER_CHAT_ALREADY_EXISTS: UserRoleStates.BOOKER,
            CreatedChatTestCase.BOOKING_CHAT_FOR_VENDOR: UserRoleStates.VENDOR,
            CreatedChatTestCase.VENUE_CHAT_FOR_BOOKER: UserRoleStates.BOOKER,
            CreatedChatTestCase.VENUE_CHAT_FOR_VENDOR: UserRoleStates.VENDOR,
            CreatedChatTestCase.SUPPORT_CHAT_BOOKER: UserRoleStates.BOOKER,
            CreatedChatTestCase.SUPPORT_CHAT_VENDOR: UserRoleStates.VENDOR,
        }
        expected_user_role = user_role_mapping.get(test_case)

        req['account'] = await self._get_account(conn, expected_user_role)

        store = CreatedChat(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn, test_case)
        )
        space_id = extracted_space_id_protocol.space_id
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        extracted_venue_id_protocol = (
            await self._get_extracted_venue_id_protocol(conn, test_case)
        )
        venue_id = extracted_venue_id_protocol.venue_id
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()

        extracted_booking_id_protocol = (
            await self._get_extracted_booking_id_protocol(conn, test_case)
        )
        booking_id = extracted_booking_id_protocol.booking_id
        store.input(extracted_booking_id_protocol)
        assert not store.is_active()

        sync_chat_parties_protocol = await self._get_sync_chat_protocol(
            db_protocol_rollback,
            req['account'],
            space_id,
            booking_id,
            venue_id,
        )
        store.input(sync_chat_parties_protocol)
        assert not store.is_active()

        chat = None
        if (
            test_case
            == CreatedChatTestCase.BOOKING_CHAT_FOR_BOOKER_CHAT_ALREADY_EXISTS
        ):
            chat = await conn.fetchrow(
                """
                insert into chat(chat_type, organisation_id, account_id, entity_id, chat_user_id)
                select 'BOOKING'::chattypes, 1, $1, $2, $3
                returning *;
                """,
                req['account'].account_id,
                booking_id,
                req['account'].chat_user_id,
            )
            assert chat
            chat = dict(chat)
            chat['customer_id'] = chat['account_id']
            chat.pop('account_id', None)

        chat_protocol = ChatProtocol(chat_record=chat)
        store.input(chat_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, ChatProtocol)
            assert result.chat_record.entity_id == (
                extracted_booking_id_protocol.booking_id
                or extracted_space_id_protocol.space_id
                or extracted_venue_id_protocol.venue_id
                or 0
            )

            # check the customer id is set correctly
            # for booking chat initialized by the host it must be taken from the order table
            if (
                expected_user_role == UserRoleStates.VENDOR
                and booking_id is not None
            ):
                customer_id = await conn.fetchval(
                    """
                    select  a.account_id
                    from    booking b
                    join    rel_booking_account rba on b.booking_id = rba.booking_id
                            and rba.relation_type = 'booker'::bookingaccountrelationtypes
                    join    account a on rba.account_id = a.account_id
                    where   b.booking_id = $1
                    """,
                    booking_id,
                )
                assert result.chat_record.customer_id == customer_id
            else:
                assert (
                    result.chat_record.customer_id == req['account'].account_id
                )

            assert result.chat_record.chat_type == expected_chat_type.value
            assert not result.chat_record.is_deleted

            if (
                test_case
                == CreatedChatTestCase.BOOKING_CHAT_FOR_BOOKER_CHAT_ALREADY_EXISTS
            ):
                assert result.chat_record.chat_id == chat['chat_id']


@pytest.mark.asyncio
class TestChatMessage:
    _chat_record = {
        'chat_id': 1,
        'chat_type': ChatType.BOOKING.value,
        'channel_id': '3467ushghsjlha',
        'organisation_id': 1,
        'customer_id': 1,
        'entity_id': 1,
        'is_deleted': False,
    }

    def _get_chat_message_protocol(self, test_case):
        message = {
            'text': 'Message text',
            'message_type': ChatMessageType.DISPUTE.value,
        }
        is_sent = False
        chat = ChatModel(**self._chat_record)

        if test_case == 'no_chat':
            chat = None
        elif test_case == 'no_message':
            message = None
        elif test_case == 'message_has_been_already_sent':
            is_sent = True

        return ChatMessageProtocol(
            chat=chat,
            message=message,
            is_message_sent=is_sent,
        )

    @pytest.mark.parametrize(
        'test_case',
        # 'is_dispute_allowed,is_dispute_message_provided,expected_error,is_message_sent',
        [
            'message_has_been_already_sent',
            'no_chat',
            'no_message',
            'all_ok',
        ],
    )
    async def test_chat_message(
        self,
        account_protocol,  # conftest fixture
        mocked_chat_client,  # conftest fixture
        test_case,
    ):
        req = make_mocked_request('POST', '/')
        req['account'] = account_protocol.account
        test_case_result_map = {
            'message_has_been_already_sent': True,
            'no_chat': False,
            'no_message': False,
            'all_ok': True,
        }

        store = ChatMessage(request=req)

        chat_message_protocol = self._get_chat_message_protocol(test_case)
        store.input(chat_message_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, ChatMessageProtocol)
        assert result.is_message_sent == test_case_result_map[test_case]

        if test_case == 'no_chat':
            assert not result.chat
        else:
            assert result.chat


class CreatedChatTokensTestCase(enum.Enum):
    USER_REGISTERED_BY_EMAIL = enum.auto()
    USER_REGISTERED_BY_SOCIAL_NETWORK = enum.auto()
    USERS_REGISTERED_BY_INVITATION = enum.auto()


@pytest.mark.asyncio
class TestCreatedChatTokens:
    @staticmethod
    async def _get_account_protocol(conn, test_case):
        protocol = None

        account = await conn.fetchrow(
            """
            select  *
            ,       'kj3qhtgiha' as access_token
            ,       '5872690qugljak' as refresh_token
            from    account
            order by random()
            limit   1;
            """,
        )
        assert account
        if test_case in [
            CreatedChatTokensTestCase.USER_REGISTERED_BY_EMAIL,
            CreatedChatTokensTestCase.USER_REGISTERED_BY_SOCIAL_NETWORK,
        ]:
            protocol = AccountProtocol(account=account)
        elif (
            test_case
            == CreatedChatTokensTestCase.USERS_REGISTERED_BY_INVITATION
        ):
            account = dict(account)
            account.pop('access_token')
            account.pop('refresh_token')
            protocol = CreatedTeamMemberAccountsProtocol(
                existing_accounts=[],
                new_accounts=[AccountModel(**account)],
            )
        assert protocol
        return protocol

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            # Users are registered by the vendor team invitation
            (
                CreatedChatTokensTestCase.USERS_REGISTERED_BY_INVITATION,
                not_raises(Exception),
            ),
        ],
    )
    async def test_created_chat_tokens(
        self,
        mocked_chat_client,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = CreatedChatTokens()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        account_protocol = await self._get_account_protocol(conn, test_case)
        store.input(account_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, CreatedChatTokensProtocol)
            assert result.are_tokens_created

            # check the account records are updated with chat tokens
            if (
                test_case
                != CreatedChatTokensTestCase.USERS_REGISTERED_BY_INVITATION
            ):
                account_id = account_protocol.account_record.account_id
                account_token = await conn.fetchval(
                    """
                    select chat_token from account where account_id = $1;
                    """,
                    account_id,
                )
                assert account_token
            else:
                account_ids = (
                    account.account_id
                    for account in account_protocol.new_accounts
                )
                account_tokens = await conn.fetch(
                    """
                    select chat_token from account where account_id in ($1);
                    """,
                    *account_ids,
                )
                assert all(account_tokens)


class SyncChatPartiesTestCases(enum.Enum):
    SUPPORT_CHAT_FOR_BOOKER = enum.auto()
    SUPPORT_CHAT_FOR_VENDOR = enum.auto()
    SUPPORT_CHAT_NO_ADMINS = enum.auto()
    SPACE_CHAT_FOR_BOOKER = enum.auto()
    VENUE_CHAT_FOR_BOOKER = enum.auto()
    BOOKING_CHAT_FOR_BOOKER = enum.auto()
    BOOKING_CHAT_FOR_VENDOR = enum.auto()
    BOOKING_CHAT_FOR_PAYER = enum.auto()


@pytest.mark.asyncio
class TestChatPartiesSynchronizer:
    @staticmethod
    async def _get_extracted_space_id_protocol(conn, test_case):
        space_id = None

        if test_case in (SyncChatPartiesTestCases.SPACE_CHAT_FOR_BOOKER,):
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                order by random()
                limit   1;
                """
            )
            assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @staticmethod
    async def _get_extracted_booking_id_protocol(conn, test_case):
        booking_id = None

        if test_case in (
            SyncChatPartiesTestCases.BOOKING_CHAT_FOR_BOOKER,
            SyncChatPartiesTestCases.BOOKING_CHAT_FOR_PAYER,
            SyncChatPartiesTestCases.BOOKING_CHAT_FOR_VENDOR,
        ):
            booking_id = await conn.fetchval(
                """
                select  b.booking_id
                from    booking b
                join    "space" s on b.space_id = s.space_id
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                left join rel_booking_account rba on b.booking_id = rba.booking_id
                and     rba.relation_type = 'payer'::bookingaccountrelationtypes
                where   rba.account_id is null -- no booking payer for booking
                order by random()
                limit   1;
                """
            )
            assert booking_id
        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @staticmethod
    async def _get_extracted_venue_id_protocol(conn, test_case):
        venue_id = None

        if test_case == SyncChatPartiesTestCases.VENUE_CHAT_FOR_BOOKER:
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                order by random()
                limit   1;
                """
            )
            assert venue_id
        return ExtractedVenueIdProtocol(venue_id=venue_id)

    @staticmethod
    async def _get_account(conn, test_case, booking_id):
        account = None

        if test_case in (
            SyncChatPartiesTestCases.SUPPORT_CHAT_FOR_BOOKER,
            SyncChatPartiesTestCases.SUPPORT_CHAT_NO_ADMINS,
            SyncChatPartiesTestCases.SPACE_CHAT_FOR_BOOKER,
            SyncChatPartiesTestCases.VENUE_CHAT_FOR_BOOKER,
        ):
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                and     a.account_state = 'BOOKER'::accountstates;
                """
            )
            assert account
        elif test_case in (
            SyncChatPartiesTestCases.BOOKING_CHAT_FOR_BOOKER,
            SyncChatPartiesTestCases.BOOKING_CHAT_FOR_PAYER,
        ):
            # get booker
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                join    rel_booking_account rba on a.account_id = rba.account_id
                join    booking b on rba.booking_id = b.booking_id
                where   b.booking_id = $1 and rba.relation_type = 'booker'::bookingaccountrelationtypes;
                """,
                booking_id,
            )
            assert account

            # add booking payer
            random_user = await conn.fetchrow(
                """
                select  a.*
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                left join rel_booking_account rba on a.account_id = rba.account_id
                where   aor.account_id is null
                and     rba.account_id is null
                order by random()
                limit   1;
                """
            )
            assert random_user
            await conn.execute(
                """
                insert into rel_booking_account(account_id, booking_id, relation_type)
                select $1, $2, 'payer'::bookingaccountrelationtypes;
                """,
                random_user['account_id'],
                booking_id,
            )
            await conn.execute(
                """
                update account a
                set account_state = 'BOOKER'::accountstates
                where a.account_id in ($1, $2);
                """,
                account['account_id'],
                random_user['account_id'],
            )
            account = random_user
        elif test_case in (
            SyncChatPartiesTestCases.SUPPORT_CHAT_FOR_VENDOR,
            SyncChatPartiesTestCases.BOOKING_CHAT_FOR_VENDOR,
        ):
            account = await conn.fetchrow(
                """
                select  a.*, o.organisation_id, r.role_type
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    "role" r on aor.role_id = r.role_id
                join    organisation o on aor.organisation_id = o.organisation_id
                where   a.account_state = 'VENDOR'::accountstates;
                """
            )
            assert account

        return AccountModel(**account)

    @pytest.mark.parametrize(
        'test_case',
        [
            SyncChatPartiesTestCases.SUPPORT_CHAT_FOR_BOOKER,
            SyncChatPartiesTestCases.SUPPORT_CHAT_FOR_VENDOR,
            SyncChatPartiesTestCases.SUPPORT_CHAT_NO_ADMINS,
            SyncChatPartiesTestCases.SPACE_CHAT_FOR_BOOKER,
            SyncChatPartiesTestCases.VENUE_CHAT_FOR_BOOKER,
            SyncChatPartiesTestCases.BOOKING_CHAT_FOR_BOOKER,
            SyncChatPartiesTestCases.BOOKING_CHAT_FOR_VENDOR,
            SyncChatPartiesTestCases.BOOKING_CHAT_FOR_PAYER,
        ],
    )
    async def test_chat_parties_synchronizer(
        self,
        mocked_chat_client,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        extracted_booking_id_protocol = (
            await self._get_extracted_booking_id_protocol(conn, test_case)
        )
        booking_id = extracted_booking_id_protocol.booking_id

        req['account'] = await self._get_account(conn, test_case, booking_id)

        store = ChatPartiesSynchronizer(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn, test_case)
        )
        store.input(extracted_space_id_protocol)
        assert not store.is_active()
        space_id = extracted_space_id_protocol.space_id

        store.input(extracted_booking_id_protocol)
        assert not store.is_active()

        extracted_venue_id_protocol = (
            await self._get_extracted_venue_id_protocol(conn, test_case)
        )
        store.input(extracted_venue_id_protocol)
        assert store.is_active()
        venue_id = extracted_venue_id_protocol.venue_id

        if test_case == SyncChatPartiesTestCases.SUPPORT_CHAT_NO_ADMINS:
            # remove admin accounts from DB
            await conn.execute(
                """
                update  account a
                set     is_admin = false
                where   a.is_admin = true;
                """
            )

        current_user_chat_id = req['account'].chat_user_id

        result = await store.output()
        assert isinstance(result, SyncedChatPartiesProtocol)
        assert result.are_synced

        # check the current user ID is in the sync list
        assert str(current_user_chat_id) in result.user_ids

        participants = []
        if test_case in (
            SyncChatPartiesTestCases.SUPPORT_CHAT_FOR_BOOKER,
            SyncChatPartiesTestCases.SUPPORT_CHAT_FOR_VENDOR,
            SyncChatPartiesTestCases.SUPPORT_CHAT_NO_ADMINS,
        ):
            # get chat participants
            participants = await conn.fetch(
                """
                select      a.chat_user_id
                ,           r.role_type
                ,           aor.organisation_id
                ,           i.image_url as avatar_image
                from        account a
                left join   account_organisation_role aor on a.account_id = aor.account_id
                left join   "role" r on aor.role_id = r.role_id
                left join   "image" i on a.account_id = i.entity_id and i.entity_type = 'ACCOUNT'::imageentitytypes
                where       a.is_admin is true
                order by    a.account_id;
                """
            )
        elif test_case in (
            SyncChatPartiesTestCases.SPACE_CHAT_FOR_BOOKER,
            SyncChatPartiesTestCases.VENUE_CHAT_FOR_BOOKER,
        ):
            # get chat participants
            participants = await conn.fetch(
                """
                select      a.chat_user_id
                from        account a
                join   		account_organisation_role aor on a.account_id = aor.account_id
                join        organisation o on aor.organisation_id = o.organisation_id
                join        "role" r on aor.role_id = r.role_id
                left join   venue v on o.organisation_id = v.organisation_id
                left join   space s on v.venue_id = s.venue_id
                where       case when $1::int is not null then v.venue_id = $1::int else true end
                and         case when $2::int is not null then s.space_id = $2::int else true end;
                """,
                venue_id,
                space_id,
            )
            assert participants
        elif test_case in (
            SyncChatPartiesTestCases.BOOKING_CHAT_FOR_BOOKER,
            SyncChatPartiesTestCases.BOOKING_CHAT_FOR_VENDOR,
            SyncChatPartiesTestCases.BOOKING_CHAT_FOR_PAYER,
        ):
            # get chat participants
            participants = await conn.fetch(
                """
                select      a.chat_user_id
                from        booking b
                join   		rel_booking_account rba on b.booking_id = rba.booking_id
                join   		account a on rba.account_id = a.account_id
                left join   account_organisation_role aor on aor.account_id = a.account_id
                left join   organisation o on o.organisation_id = aor.organisation_id
                left join	"role" r on r.role_id = aor.role_id
                where       b.booking_id = $2
                and         a.account_id != $1
                union all
                select      a.chat_user_id
                from        booking b
                join   		organisation o on b.organisation_id = o.organisation_id
                join        account_organisation_role aor on aor.organisation_id = o.organisation_id
                join        account a on a.account_id = aor.account_id
                join        "role" r on r.role_id = aor.role_id
                where       b.booking_id = $2
                and         a.account_id != $1;
                """,
                req['account'].account_id,
                booking_id,
            )
            assert participants

        for participant in participants:
            assert str(participant['chat_user_id']) in result.user_ids


class UpdatedChatParticipantTestCase(enum.Enum):
    TEAM_MEMBER_ADDED_AND_CHAT_EXISTS = enum.auto()
    TEAM_MEMBER_ADDED_AND_NO_CHATS_EXIST = enum.auto()
    PAYER_ADDED_AND_CHAT_EXISTS = enum.auto()
    PAYER_ADDED_AND_NO_CHATS_EXIST = enum.auto()


@pytest.mark.asyncio
class TestUpdatedChatParticipants:
    @staticmethod
    async def _get_accounts_protocol(conn):
        # get random account
        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            left join account_organisation_role aor on a.account_id = aor.account_id
            where   aor.account_id is null
            order by random()
            limit   1;
            """,
        )
        assert account

        # get account organisation record
        aor_record = await conn.fetchrow(
            """
            select  aor.*
            from    account_organisation_role aor
            join    account a on aor.account_id = a.account_id
            order by random()
            limit   1;
            """
        )
        assert aor_record

        # add account as a team member
        await conn.execute(
            """
            insert into account_organisation_role(account_id, organisation_id, role_id)
            values(
                $1, $2, (select role_id from "role" where role_type = 'VENUE_MANAGER'::roletype)
            );
            """,
            account['account_id'],
            aor_record['organisation_id'],
        )
        account = AccountModel(**account)
        account.organisation_id = aor_record['organisation_id']
        return AccountsProtocol(accounts=[account])

    async def _get_booking_account_protocol(self, conn):
        # get random account
        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            left join rel_booking_account rba on a.account_id = rba.account_id
            and     rba.relation_type = 'payer'::bookingaccountrelationtypes
            where   rba.account_id is null
            order by random()
            limit   1;
            """,
        )
        assert account

        # get random booking without payers
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            left join rel_booking_account rba on b.booking_id = rba.booking_id
            and     rba.relation_type = 'payer'::bookingaccountrelationtypes
            where   rba.account_id is null
            order by random()
            limit   1;
            """
        )
        assert booking_id

        # add account as a payer
        await conn.execute(
            """
            insert into rel_booking_account(account_id, booking_id, relation_type)
            values($1, $2, 'payer'::bookingaccountrelationtypes);
            """,
            account['account_id'],
            booking_id,
        )
        self._booking_id = booking_id
        return BookingAccountProtocol(
            payer=AccountModel(**account), booker=None
        )

    @pytest.mark.parametrize(
        'test_case,expected_error,has_updates',
        [
            (
                UpdatedChatParticipantTestCase.TEAM_MEMBER_ADDED_AND_CHAT_EXISTS,
                not_raises(Exception),
                True,
            ),
            (
                UpdatedChatParticipantTestCase.TEAM_MEMBER_ADDED_AND_NO_CHATS_EXIST,
                not_raises(Exception),
                False,
            ),
            (
                UpdatedChatParticipantTestCase.PAYER_ADDED_AND_CHAT_EXISTS,
                not_raises(Exception),
                True,
            ),
            (
                UpdatedChatParticipantTestCase.PAYER_ADDED_AND_NO_CHATS_EXIST,
                not_raises(Exception),
                False,
            ),
        ],
    )
    async def test_updated_chat_participants(
        self,
        mocked_chat_client,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
        has_updates,
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'chat')

        store = UpdatedChatParticipants()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if test_case in (
            UpdatedChatParticipantTestCase.TEAM_MEMBER_ADDED_AND_CHAT_EXISTS,
            UpdatedChatParticipantTestCase.TEAM_MEMBER_ADDED_AND_NO_CHATS_EXIST,
        ):
            accounts_protocol = await self._get_accounts_protocol(conn)
            store.input(accounts_protocol)
            assert store.is_active()

            if (
                test_case
                == UpdatedChatParticipantTestCase.TEAM_MEMBER_ADDED_AND_CHAT_EXISTS
            ):
                # create chat record
                await conn.execute(
                    """
                    insert into chat(chat_type, organisation_id, account_id, entity_id, chat_user_id)
                    values(
                        'SPACE'::chattypes,
                        $1,
                        $2,
                        (select space_id from "space" order by random() limit 1),
                        $3
                    );
                    """,
                    accounts_protocol.accounts[0].organisation_id,
                    accounts_protocol.accounts[0].account_id,
                    accounts_protocol.accounts[0].chat_user_id,
                )
        elif test_case in (
            UpdatedChatParticipantTestCase.PAYER_ADDED_AND_CHAT_EXISTS,
            UpdatedChatParticipantTestCase.PAYER_ADDED_AND_NO_CHATS_EXIST,
        ):
            booking_account_protocol = (
                await self._get_booking_account_protocol(conn)
            )
            store.input(booking_account_protocol)
            assert not store.is_active()

            created_chat_tokens_protocol = CreatedChatTokensProtocol(
                are_tokens_created=True
            )
            store.input(created_chat_tokens_protocol)
            assert store.is_active()

            if (
                test_case
                == UpdatedChatParticipantTestCase.PAYER_ADDED_AND_CHAT_EXISTS
            ):
                # create chat record
                await conn.execute(
                    """
                    insert into chat(chat_type, organisation_id, account_id, entity_id, chat_user_id)
                    values(
                        'BOOKING'::chattypes,
                        (select organisation_id from booking where booking_id = $1),
                        $2,
                        $1,
                        $3
                    );
                    """,
                    self._booking_id,
                    booking_account_protocol.payer.account_id,
                    booking_account_protocol.payer.chat_user_id,
                )

        with expected_error:
            result = await store.output()
            assert isinstance(result, UpdatedChatParticipantsProtocol)
            assert result.are_updated == has_updates


class SpecificChatTestCase(enum.Enum):
    EXISTING_BOOKING_CHAT = enum.auto()
    NO_BOOKING_CHATS_EXIST = enum.auto()
    NO_BOOKING_ID_IN_REQUEST = enum.auto()


@pytest.mark.asyncio
class TestSpecificBookingChat:
    @staticmethod
    async def _get_extracted_booking_id_protocol(conn, test_case):
        booking_id = None

        if test_case in (
            SpecificChatTestCase.EXISTING_BOOKING_CHAT,
            SpecificChatTestCase.NO_BOOKING_CHATS_EXIST,
        ):
            booking_id = await conn.fetchval(
                """
                select  b.booking_id
                from    booking b
                join    "space" s on b.space_id = s.space_id
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                join    rel_booking_account rba on b.booking_id = rba.booking_id
                and     rba.relation_type = 'booker'::bookingaccountrelationtypes
                join    account booker on rba.account_id = booker.account_id
                order by random()
                limit   1;
                """
            )
            assert booking_id
        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @staticmethod
    async def _get_account(conn, booking_id):
        where = V('b.booking_id') == booking_id if booking_id else V('true')
        account = await conn.fetchrow_b(
            """
            select  a.*
            from    account a
            join    rel_booking_account rba on a.account_id = rba.account_id
            join    booking b on rba.booking_id = b.booking_id
            where   :where;
            """,
            where=where,
        )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'test_case,expected_error,is_chat_fetched',
        [
            (
                SpecificChatTestCase.EXISTING_BOOKING_CHAT,
                not_raises(Exception),
                True,
            ),
            (
                SpecificChatTestCase.NO_BOOKING_CHATS_EXIST,
                not_raises(Exception),
                False,
            ),
            (
                SpecificChatTestCase.NO_BOOKING_ID_IN_REQUEST,
                not_raises(Exception),
                False,
            ),
        ],
    )
    async def test_specific_booking_chat(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
        is_chat_fetched,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        extracted_booking_id_protocol = (
            await self._get_extracted_booking_id_protocol(conn, test_case)
        )
        booking_id = extracted_booking_id_protocol.booking_id

        req['account'] = await self._get_account(conn, booking_id)

        await truncate_table(conn, 'chat')

        store = SpecificBookingChat(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        store.input(extracted_booking_id_protocol)
        assert store.is_active()

        account_id = req['account'].account_id
        chat_user_id = req['account'].chat_user_id

        if test_case == SpecificChatTestCase.EXISTING_BOOKING_CHAT:
            await conn.execute(
                """
                insert into chat(chat_type, organisation_id, account_id, entity_id, chat_user_id)
                select 'BOOKING'::chattypes, 1, $1, $2, $3;
                """,
                account_id,
                booking_id,
                chat_user_id,
            )

        with expected_error:
            result = await store.output()
            assert isinstance(result, ChatProtocol)
            assert bool(result.chat_record) == is_chat_fetched


@pytest.mark.asyncio
class TestPreparedBookingDisputeMessage:
    @staticmethod
    def _get_extracted_booking_update_fields_protocol(test_case):
        booking_fields = {'dispute_text': 'Dispute text'}

        if test_case == 'no_dispute_text':
            booking_fields['dispute_text'] = None
        return ExtractedBookingUpdateFieldsProtocol(
            booking_fields=BookingUpdateModel(**booking_fields)
        )

    @staticmethod
    def _get_chat_protocol(test_case):
        chat = (
            {
                'chat_id': 1,
                'chat_type': ChatType.SPACE.value,
                'channel_id': '1',
                'organisation_id': 1,
                'customer_id': 1,
                'entity_id': 1,
            }
            if test_case != 'no_chat'
            else None
        )
        return ChatProtocol(chat_record=chat)

    @staticmethod
    def _get_allowed_dispute_opening_protocol(test_case):
        is_allowed = test_case != 'dispute_is_not_allowed'
        return AllowedDisputeOpeningProtocol(
            is_dispute_allowed=is_allowed, denial_reasons=[]
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'has_dispute_text',
            'no_chat',
            'no_dispute_text',
            'dispute_is_not_allowed',
        ],
    )
    async def test_prepared_booking_dispute_message(
        self,
        test_case,
    ):
        store = PreparedBookingDisputeMessage()

        extracted_booking_update_fields_protocol = (
            self._get_extracted_booking_update_fields_protocol(test_case)
        )
        store.input(extracted_booking_update_fields_protocol)
        assert not store.is_active()

        chat_protocol = self._get_chat_protocol(test_case)
        store.input(chat_protocol)
        assert not store.is_active()

        allowed_dispute_opening_protocol = (
            self._get_allowed_dispute_opening_protocol(test_case)
        )
        store.input(allowed_dispute_opening_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, ChatMessageProtocol)
        assert bool(result.message) == (test_case in ('has_dispute_text',))


@pytest.mark.asyncio
class TestPreparedSpaceVisitMessage:
    @staticmethod
    def _get_extracted_chat_event_name_protocol(test_case):
        event_name = ChatMessageType.SPACE_VISIT_REQUESTED

        if test_case == 'not_valid_event_name':
            event_name = ChatMessageType.DISPUTE
        return ExtractedChatEventNameProtocol(event_name=event_name)

    @staticmethod
    def _get_chat_protocol(test_case):
        chat = (
            {
                'chat_id': 1,
                'chat_type': ChatType.SPACE.value,
                'channel_id': '1',
                'organisation_id': 1,
                'customer_id': 1,
                'entity_id': 1,
            }
            if test_case != 'no_chat'
            else None
        )
        return ChatProtocol(chat_record=chat)

    @staticmethod
    async def _get_extracted_space_id_protocol(conn, test_case):
        space_id = (
            await conn.fetchval(
                """
            select  space_id
            from    "space"
            order by random()
            limit   1;
            """
            )
            if test_case != 'no_space_id'
            else None
        )
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'no_chat',
            'not_valid_event_name',
            'no_space_id',
            'all_ok',
        ],
    )
    async def test_prepared_space_visit_message(
        self,
        test_case,
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = account_protocol.account
        store = PreparedSpaceVisitMessage(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_chat_event_name_protocol = (
            self._get_extracted_chat_event_name_protocol(test_case)
        )
        store.input(extracted_chat_event_name_protocol)
        assert not store.is_active()

        chat_protocol = self._get_chat_protocol(test_case)
        store.input(chat_protocol)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn, test_case)
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, ChatMessageProtocol)
        assert bool(result.message) == (test_case in ('all_ok',))
