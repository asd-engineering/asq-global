"""
backend.tests.team.test_stores
"""

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountsProtocol
from backend.apps.account.types import UserRoleStates, LocaleType
from backend.apps.chat.stores.protocols import (
    CreatedChatTokensProtocol,
)
from backend.apps.role.models import RoleModel
from backend.apps.role.stores.protocols import RoleProtocol
from backend.apps.team.extractors.protocols import (
    ExtractedEmailsProtocol,
    ExtractedEmailProtocol,
)
from backend.apps.team.stores.all_team_members import AllTeamMembers
from backend.apps.team.stores.created_team_member_accounts import (
    CreatedTeamMemberAccounts,
)
from backend.apps.team.stores.created_venue_managers import (
    CreatedVenueManagers,
)
from backend.apps.team.stores.invited_accounts import InvitedAccounts
from backend.apps.team.stores.protocols import (
    InvitedAccountsProtocol,
    CreatedTeamMemberAccountsProtocol,
)
from backend.apps.team.stores.removed_team_member import RemovedTeamMember
from backend.apps.team.stores.sent_invitation import SentInvitation
from backend.tests.conftest import not_raises
from backend.utils.exceptions import (
    RecordCreatingError,
    ApiAccessError,
    JsonBadRequest,
)


@pytest.mark.asyncio
class TestSentInvitation:
    @staticmethod
    async def _get_valid_role_protocol(db_protocol_rollback):
        conn = db_protocol_rollback.connection
        role = await conn.fetchrow(
            '''
            select  r.*
            from    role r
            where   r.role_type = 'VENUE_MANAGER'
            limit   1;
            '''
        )
        assert role
        return RoleProtocol(role=RoleModel(**role))

    @staticmethod
    async def _get_vendor_account(conn):
        account = await conn.fetchrow(
            '''
            select  a.*, r.role_type, aor.organisation_id, o.organisation_name
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    role r on aor.role_id = r.role_id
            join    organisation o on aor.organisation_id = o.organisation_id
            where   r.role_type = 'OWNER'
            order by random()
            limit   1;
            '''
        )
        assert account
        return AccountModel(**account)

    @staticmethod
    async def _get_booker_account(db_protocol_rollback):
        conn = db_protocol_rollback.connection
        account = await conn.fetchrow(
            '''
            select  a.*, r.role_type, aor.organisation_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    role r on aor.role_id = r.role_id
            join    organisation o on aor.organisation_id = o.organisation_id
            where   r.role_type = 'OWNER'
            order by random()
            limit   1;
            '''
        )
        assert account
        return AccountModel(**account)

    async def _create_venue_manger(
        self, db_protocol_rollback, organisation_id, role_id
    ):
        account = await self._get_booker_account(db_protocol_rollback)
        conn = db_protocol_rollback.connection
        account = await conn.fetchrow(
            '''
            with _inserted_account_organisation_role as (
                insert into account_organisation_role(account_id, organisation_id, role_id)
                values      ($1, $2, $3)
                returning   account_id, organisation_id, role_id
            )
            select  a.account_id
            ,       a.email
            ,       a.first_name
            ,       a.last_name
            ,       a.phone
            ,       a.is_subscribed
            ,       a.locale
            ,       a.social_networks
            ,       a.email_verified
            ,       a.phone_verified
            ,       a.is_pending_update
            ,       a.account_state
            ,       r.role_type
            ,       aor.organisation_id
            from    account a
            left join    _inserted_account_organisation_role aor on aor.account_id = a.account_id
            left join    organisation o on aor.organisation_id = o.organisation_id
            left join    "role" r on r.role_id = aor.role_id
            where   o.organisation_id = $2;
            ''',
            account.account_id,
            organisation_id,
            role_id,
        )
        assert account
        return AccountModel(**account)

    async def _get_registered_accounts(self, db_protocol_rollback):
        account = await self._get_booker_account(db_protocol_rollback)
        return InvitedAccountsProtocol(
            new_accounts=[], existing_accounts=[account]
        )

    @staticmethod
    async def _get_new_accounts(db_protocol_rollback):
        return InvitedAccountsProtocol(
            new_accounts=['test+345@gmail.com'], existing_accounts=[]
        )

    async def _get_created_account(
        self, db_protocol_rollback, account_id, role_id
    ):
        account = await self._get_booker_account(db_protocol_rollback)
        return CreatedTeamMemberAccountsProtocol(
            existing_accounts=[account], new_accounts=[]
        )

    async def _get_created_account_already_manager(
        self, db_protocol_rollback, organisation_id, role_id
    ):
        account = await self._create_venue_manger(
            db_protocol_rollback, organisation_id, role_id
        )
        return CreatedTeamMemberAccountsProtocol(
            existing_accounts=[account], new_accounts=[]
        )

    async def _get_venue_manager(
        self, db_protocol_rollback, organisation_id, role_id
    ):
        account = await self._create_venue_manger(
            db_protocol_rollback, organisation_id, role_id
        )
        return AccountsProtocol(accounts=[account])

    @pytest.mark.parametrize(
        'all_users_protocol',
        [
            '_get_registered_accounts',
            '_get_new_accounts',
        ],
    )
    async def test_created_team_member_accounts(
        self, db_protocol_rollback, all_users_protocol
    ):
        created_team_member_accounts = CreatedTeamMemberAccounts()
        created_team_member_accounts.input(db_protocol_rollback)
        assert not created_team_member_accounts.is_active()

        users_protocol = await getattr(self, all_users_protocol)(
            db_protocol_rollback
        )

        created_team_member_accounts.input(users_protocol)
        assert created_team_member_accounts.is_active()

        result = await created_team_member_accounts.output()
        assert isinstance(result, CreatedTeamMemberAccountsProtocol)

    async def test_sent_invitation(
        self,
        db_protocol_rollback,
        mocked_aiohttp_request,  # conftest fixture
        monkeypatch,
    ):
        conn = db_protocol_rollback.connection
        vendor = await self._get_vendor_account(conn)
        mocked_aiohttp_request['account'] = vendor

        store = SentInvitation(request=mocked_aiohttp_request)

        monkeypatch.setattr(
            'backend.apps.team.stores.sent_invitation',
            lambda x: x,
        )

        role_protocol = await self._get_valid_role_protocol(
            db_protocol_rollback
        )
        all_team_members_protocol = await self._get_venue_manager(
            db_protocol_rollback,
            vendor.organisation_id,
            role_protocol.role.role_id,
        )
        store.input(all_team_members_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, AccountsProtocol)
        assert result.accounts


@pytest.mark.asyncio
class TestInvitedAccounts:
    @staticmethod
    async def _get_existing_user_email(conn):
        return await conn.fetchval(
            """
            select  a.email
            from    account a
            left join account_organisation_role aor on a.account_id = aor.account_id
            where   aor.account_id is null
            order by random()
            limit   1;
            """
        )

    @staticmethod
    async def _get_existing_team_member_email(conn):
        return await conn.fetchval(
            """
            select  a.email
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            order by random()
            limit   1;
            """
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('only_new_user_invited', not_raises(Exception)),
            ('only_existing_user_invited', not_raises(Exception)),
            ('both_new_and_existing_invited', not_raises(Exception)),
            ('both_new_and_other_member_invited', not_raises(Exception)),
            (
                'both_existing_user_and_other_member_invited',
                not_raises(Exception),
            ),
            (
                'member_of_another_organisation_invited',
                pytest.raises(JsonBadRequest),
            ),
        ],
    )
    async def test_invited_accounts(
        self,
        db_protocol_rollback,
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        invited_accounts = InvitedAccounts()
        invited_accounts.input(db_protocol_rollback)
        assert not invited_accounts.is_active()

        emails = []
        if test_case == 'only_new_user_invited':
            emails.append('new_user@asq.global')
        elif test_case == 'only_existing_user_invited':
            emails.append(await self._get_existing_user_email(conn))
        elif test_case == 'member_of_another_organisation_invited':
            emails.append(await self._get_existing_team_member_email(conn))
        elif test_case == 'both_new_and_existing_invited':
            emails.extend(
                (
                    'new_user@asq.global',
                    await self._get_existing_user_email(conn),
                )
            )

        elif test_case == 'both_new_and_other_member_invited':
            emails.extend(
                (
                    'new_user@asq.global',
                    await self._get_existing_team_member_email(conn),
                )
            )

        elif test_case == 'both_existing_user_and_other_member_invited':
            emails.extend(
                (
                    await self._get_existing_user_email(conn),
                    await self._get_existing_team_member_email(conn),
                )
            )

        emails_protocol = ExtractedEmailsProtocol(emails=emails)
        invited_accounts.input(emails_protocol)
        assert invited_accounts.is_active()

        with expected_error:
            result = await invited_accounts.output()
            assert isinstance(result, InvitedAccountsProtocol)

            if test_case in (
                'only_new_user_invited',
                'both_new_and_other_member_invited',
            ):
                assert result.new_accounts[0] == emails[0]
                assert not result.existing_accounts
            elif test_case in (
                'only_existing_user_invited',
                'both_existing_user_and_other_member_invited',
            ):
                assert not result.new_accounts
                assert result.existing_accounts[0].email == emails[0]
            elif test_case == 'both_new_and_existing_invited':
                assert result.new_accounts[0] == emails[0]
                assert result.existing_accounts[0].email == emails[1]


@pytest.mark.asyncio
class TestAllTeamMembers:
    @staticmethod
    async def _add_new_team_member(conn, organisation_id):
        role_id = await conn.fetchval(
            """
            select role_id from "role" where role_type = 'VENUE_MANAGER'::roletype;
            """
        )
        assert role_id

        team_member_id = await conn.fetchval(
            """
            insert into account_organisation_role(account_id, organisation_id, role_id)
            select      a.account_id, $1, $2
            from        account a
            left join   account_organisation_role aor on a.account_id = aor.account_id
            where       aor.account_id is null
            limit       1
            returning   account_id;
            """,
            organisation_id,
            role_id,
        )
        assert team_member_id

        # set user avatar
        await conn.execute(
            """
            delete from image where entity_id = $1 and entity_type = 'ACCOUNT'::imageentitytypes;
            """,
            team_member_id,
        )
        await conn.execute(
            """
            insert into image(entity_id, entity_type, "order", image_url)
            values (
                $1,
                'ACCOUNT'::imageentitytypes,
                0,
                'https://media.asq.global/examples/account/2_oeu5dMy8n.jpg'
            )
            """,
            team_member_id,
        )

    async def test_all_team_members(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        # get random owner account with avatar image
        account = await conn.fetchrow(
            """
            select  a.*, r.role_type, aor.organisation_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    role r on aor.role_id = r.role_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    image i on i.entity_id = a.account_id and i.entity_type = 'ACCOUNT'::imageentitytypes
            where   r.role_type = 'OWNER'
            order by random()
            limit   1;
            """
        )
        assert account
        account_id = account['account_id']
        organisation_id = account['organisation_id']
        assert organisation_id

        req['account'] = AccountModel(**account)

        # clean all the mock team members (if exist)
        await conn.execute(
            """
            delete from account_organisation_role
            where account_id != $1 and organisation_id = $2;
            """,
            account_id,
            organisation_id,
        )

        # add new team member
        await self._add_new_team_member(conn, organisation_id)

        store = AllTeamMembers(request=req)

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, AccountsProtocol)
        assert result.accounts

        # check the query returns the user avatars
        assert all(user.avatar_image for user in result.accounts)


@pytest.mark.asyncio
class TestRemovedTeamMember:
    @staticmethod
    async def _get_account(conn):
        account = await conn.fetchrow(
            '''
            select  a.*, r.role_type, aor.organisation_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    role r on aor.role_id = r.role_id
            join    organisation o on aor.organisation_id = o.organisation_id
            where   r.role_type = 'OWNER'
            order by random()
            limit   1;
            '''
        )
        assert account
        return AccountModel(**account)

    @staticmethod
    async def _add_new_team_member(conn, organisation_id):
        account = await conn.fetchrow(
            """
            select  a.account_id, a.email
            from    account a
            limit   1;
            """
        )
        assert account
        role_id = await conn.fetchval(
            """
            select  r.role_id
            from    role r
            where role_type = 'VENUE_MANAGER'
            limit   1;
            """
        )
        assert role_id

        # Delete if exists after test_all_team_member test
        await conn.fetchval(
            """
            delete from account_organisation_role
            where account_id = $1
            and   role_id = $2;
            """,
            account.get('account_id'),
            role_id,
        )

        record = await conn.fetchrow(
            """
            insert into account_organisation_role(account_id, organisation_id, role_id)
            values      ($1, $2, $3)
            returning   account_id, organisation_id, role_id;
            """,
            account.get('account_id'),
            organisation_id,
            role_id,
        )
        assert record
        return account

    async def test_delete_team_member(self, db_protocol_rollback):
        conn = db_protocol_rollback.connection

        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn)

        organisation_id = req['account'].organisation_id
        team_member_account = await self._add_new_team_member(
            conn, organisation_id
        )

        removed_team_member = RemovedTeamMember(request=req)
        removed_team_member.input(db_protocol_rollback)
        assert not removed_team_member.is_active()

        accepted_user_email = team_member_account.get('email')
        extracted_email = ExtractedEmailProtocol(email=accepted_user_email)
        removed_team_member.input(extracted_email)
        assert removed_team_member.is_active()

        result = await removed_team_member.output()
        assert isinstance(result, AccountsProtocol)
        assert result.accounts
        assert accepted_user_email not in (
            account.email for account in result.accounts
        )

        # check the account_organisation_role relation has been deleted but the account record hasn't
        assert not await conn.fetchval(
            """
            select account_id from account_organisation_role where account_id = $1 and organisation_id = $2;
            """,
            team_member_account['account_id'],
            organisation_id,
        )
        assert await conn.fetchval(
            """
            select account_id from account where account_id = $1;
            """,
            team_member_account['account_id'],
        )


@pytest.mark.asyncio
class TestCreatedVenueManagers:
    @staticmethod
    async def _get_account(conn, has_organisation):
        if has_organisation:
            account = await conn.fetchrow(
                '''
                select  a.*, r.role_type, aor.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    role r on aor.role_id = r.role_id
                join    organisation o on aor.organisation_id = o.organisation_id
                where   r.role_type = 'OWNER'
                order by random()
                limit   1;
                '''
            )
        else:
            account = await conn.fetchrow(
                '''
                select  a.*
                from    account a
                left join    account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                order by random()
                limit   1;
                '''
            )
        assert account
        return AccountModel(**account)

    @staticmethod
    async def _get_role_protocol(conn):
        role = await conn.fetchrow(
            '''
            select  r.role_id
            ,       r.role_name
            ,       r.role_type
            from    "role" r
            where   r.role_type = 'VENUE_MANAGER';
            '''
        )
        assert role
        return RoleProtocol(role=RoleModel(**role))

    @staticmethod
    async def _get_created_users_protocol(
        conn, is_already_member, organisation_id
    ):
        registered_users = await conn.fetch(
            """
            select  a.*
            from    account a
            left join account_organisation_role aor on a.account_id = aor.account_id
            where   aor.account_id is null
            order by random()
            limit   2;
            """
        )
        assert registered_users

        unregistered_users = await conn.fetch(
            """
            insert into account (
                email,
                first_name,
                last_name,
                is_subscribed,
                locale,
                email_verified,
                phone_verified,
                account_state,
                chat_token,
                is_pending_update,
                is_admin
            )
            values
                ('test_1@asq.global', 'Test', 'Test', false, 'EN', false, false, 'BOOKER', null, false, false),
                ('test_2@asq.global', 'Test', 'Test', false, 'EN', false, false, 'BOOKER', null, false, false)
            returning *
            """
        )
        assert unregistered_users

        if is_already_member:
            account_id = unregistered_users[0].get('account_id')
            await conn.execute(
                """
                with _selected_venue_manager_role_id as (
                    select role_id from "role" where role_type = 'VENUE_MANAGER'
                )
                insert into account_organisation_role(account_id, organisation_id, role_id)
                select      $1, $2, s.role_id
                from        _selected_venue_manager_role_id s;
                """,
                account_id,
                organisation_id,
            )
        return CreatedTeamMemberAccountsProtocol(
            existing_accounts=[
                AccountModel(**account) for account in registered_users
            ],
            new_accounts=[
                AccountModel(**account) for account in unregistered_users
            ],
        )

    @pytest.mark.parametrize(
        'is_already_member,expected_error,has_organisation',
        [
            # Invited users are not members of any team
            (False, not_raises(Exception), True),
            # At least one invited member is a member of another team
            (True, pytest.raises(RecordCreatingError), True),
            # Current user has no organisation created
            (False, pytest.raises(ApiAccessError), False),
        ],
    )
    async def test_created_venue_managers(
        self,
        db_protocol_rollback,
        is_already_member,
        expected_error,
        has_organisation,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn, has_organisation)

        store = CreatedVenueManagers(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        organisation_id = req['account'].organisation_id

        created_chat_tokens_protocol = CreatedChatTokensProtocol(
            are_tokens_created=True
        )
        store.input(created_chat_tokens_protocol)
        assert not store.is_active()

        created_unregistered_users_protocol = (
            await self._get_created_users_protocol(
                conn, is_already_member, organisation_id
            )
        )
        store.input(created_unregistered_users_protocol)
        assert not store.is_active()

        venue_manager_role_protocol = await self._get_role_protocol(conn)
        store.input(venue_manager_role_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, AccountsProtocol)
            assert result.accounts


@pytest.mark.asyncio
class TestCreatedTeamMemberAccounts:
    @staticmethod
    async def _get_registered_accounts(conn):
        # get booker account
        account = await conn.fetchrow(
            '''
            select  a.*, r.role_type, aor.organisation_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    role r on aor.role_id = r.role_id
            join    organisation o on aor.organisation_id = o.organisation_id
            where   r.role_type = 'OWNER'
            order by random()
            limit   1;
            '''
        )
        assert account
        account = AccountModel(**account)
        return InvitedAccountsProtocol(
            new_accounts=[], existing_accounts=[account]
        )

    @staticmethod
    async def _get_new_accounts(conn):
        return InvitedAccountsProtocol(
            new_accounts=['test+345@gmail.com'], existing_accounts=[]
        )

    @pytest.mark.parametrize(
        'all_users_protocol,expected_error',
        [
            ('_get_registered_accounts', not_raises(Exception)),
            ('_get_new_accounts', not_raises(Exception)),
        ],
    )
    async def test_created_unregistered_users(
        self, db_protocol_rollback, all_users_protocol, expected_error
    ):
        conn = db_protocol_rollback.connection

        store = CreatedTeamMemberAccounts()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        with expected_error:
            users_protocol = await getattr(self, all_users_protocol)(conn)

            store.input(users_protocol)
            assert store.is_active()

            result = await store.output()
            assert isinstance(result, CreatedTeamMemberAccountsProtocol)

            # check the newly created account for the members are in state VENDOR and have
            # Dutch locale by default
            assert all(
                new_user.account_state == UserRoleStates.VENDOR
                and new_user.locale == LocaleType.NL
                for new_user in result.new_accounts
            )
