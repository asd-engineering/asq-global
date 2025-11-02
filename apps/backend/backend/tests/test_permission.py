"""
backend.tests.test_permission
"""

import pytest
from aiohttp.test_utils import make_mocked_request, make_mocked_coro
from mock import Mock

from backend.apps.account.models import AccountModel
from backend.utils.exceptions import (
    ApiPermissionError,
    ApiAccessError,
    NotFoundError,
)
from backend.utils import exceptions
from backend.utils.permissions import (
    AllowAny,
    IsAuthenticated,
    IsVendor,
    HideVenueWhenUnpublished,
    HideSpaceWhenUnpublished,
    IsInstanceHiddenWhenUnpublished,
    Or,
    BasePermission,
    PermissionResponse,
    And,
    Not,
    CanDeleteAvatar,
    IsVenueOwner,
    IsSpaceOwner,
    IsCollectionOwner,
)


class TestPermission1(BasePermission):
    async def has_permission(self, request, view):
        is_allowed = request.get('cond_1')
        return PermissionResponse(
            is_allowed=bool(is_allowed), error_entity='access'
        )


class TestPermission2(BasePermission):
    async def has_permission(self, request, view):
        is_allowed = request.get('cond_2')
        return PermissionResponse(
            is_allowed=bool(is_allowed), error_entity='access'
        )


class TestPermission3(BasePermission):
    async def has_permission(self, request, view):
        is_allowed = request.get('cond_3')
        return PermissionResponse(
            is_allowed=bool(is_allowed), error_entity='access'
        )


class TestPermission4(BasePermission):
    async def has_permission(self, request, view):
        is_allowed = request.get('cond_4')
        return PermissionResponse(
            is_allowed=bool(is_allowed), error_entity='access'
        )


@pytest.mark.asyncio
class TestCondition:
    @pytest.mark.parametrize(
        'cond_1,cond_2,expected',
        [
            # First condition is met - permission granted
            (True, False, True),
            # Second condition is met - permission granted
            (False, True, True),
            # All conditions are met - permission granted
            (True, True, True),
            # No conditions are met - permission denied
            (False, False, False),
        ],
    )
    async def test_condition_or(self, cond_1, cond_2, expected):
        request = make_mocked_request('GET', '/')
        view = Mock()

        if cond_1:
            request['cond_1'] = True

        if cond_2:
            request['cond_2'] = True

        condition = Or(TestPermission1, TestPermission2)
        has_permission = await condition.has_permission(request, view)
        assert has_permission.is_allowed == expected

    @pytest.mark.parametrize(
        'cond_1,cond_2,expected',
        [
            # Both conditions are met - permission granted
            (True, True, True),
            # Only first condition is met - permission denied
            (True, False, False),
            # Only second condition is met - permission denied
            (False, True, False),
            # No conditions are met - permission denied
            (False, False, False),
        ],
    )
    async def test_condition_and(self, cond_1, cond_2, expected):
        request = make_mocked_request('GET', '/')
        view = Mock()

        if cond_1:
            request['cond_1'] = True

        if cond_2:
            request['cond_2'] = True

        condition = And(TestPermission1, TestPermission2)
        has_permission = await condition.has_permission(request, view)
        assert has_permission.is_allowed == expected

    @pytest.mark.parametrize(
        'cond,expected',
        [
            # Condition is met - permission granted
            (False, True),
            # Condition is not met - permission denied
            (True, False),
        ],
    )
    async def test_condition_not(self, cond, expected):
        request = make_mocked_request('GET', '/')
        view = Mock()

        if cond:
            request['cond_1'] = True

        condition = Not(TestPermission1)
        has_permission = await condition.has_permission(request, view)
        assert has_permission.is_allowed == expected

    @pytest.mark.parametrize(
        'cond_1,cond_2,cond_3,cond_4,expected',
        [
            # First two conditions are met - permission granted
            (True, True, False, False, True),
            # Last two conditions are met - permission granted
            (False, False, True, True, True),
            # All are met - permission granted
            (True, True, True, True, True),
            # First conditions of each pair are not met - permission denied
            (False, True, False, True, False),
            # Second conditions of each pair are not met - permission denied
            (True, False, True, False, False),
            # All are not met - permission denied
            (False, False, False, False, False),
        ],
    )
    async def test_complex_condition(
        self, cond_1, cond_2, cond_3, cond_4, expected
    ):
        request = make_mocked_request('GET', '/')
        view = Mock()

        if cond_1:
            request['cond_1'] = True

        if cond_2:
            request['cond_2'] = True

        if cond_3:
            request['cond_3'] = True

        if cond_4:
            request['cond_4'] = True

        condition = Or(
            And(TestPermission1, TestPermission2),
            And(TestPermission3, TestPermission4),
        )
        has_permission = await condition.has_permission(request, view)
        assert has_permission.is_allowed == expected


@pytest.mark.asyncio
class TestAllowAny:
    @pytest.mark.parametrize(
        'is_authenticated',
        [
            # User is not authenticated - has permission
            False,
            # User is authenticated - has permission
            True,
        ],
    )
    async def test_allow_any(self, is_authenticated):
        request = make_mocked_request('GET', '/')
        view = Mock()

        if is_authenticated:
            request['account'] = Mock()

        has_permission = await AllowAny().has_permission(request, view)
        assert has_permission.is_allowed
        assert not has_permission.error


@pytest.mark.asyncio
class TestIsAuthenticated:
    @pytest.mark.parametrize(
        'is_authenticated',
        [
            # User is not authenticated - permission denied
            False,
            # User is authenticated - has permission
            True,
        ],
    )
    async def test_is_authenticated(self, is_authenticated):
        request = make_mocked_request('GET', '/')
        view = Mock()

        if is_authenticated:
            request['account'] = Mock()

        has_permission = await IsAuthenticated().has_permission(request, view)
        assert has_permission.is_allowed == is_authenticated
        assert has_permission.error == ApiPermissionError
        assert has_permission.error_type == exceptions.ErrorTypes.GENERAL


@pytest.mark.asyncio
class TestIsVendor:
    @staticmethod
    async def _get_account(db_connected_protocol, is_vendor):
        account_state = 'VENDOR' if is_vendor else 'BOOKER'

        async with db_connected_protocol.connection.acquire() as conn:
            account = await conn.fetchrow(
                """
                select * from account where account_state = $1::accountstates
                """,
                account_state,
            )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'is_authenticated,is_vendor',
        [
            # User is not authenticated - permission denied
            (False, False),
            # User is authenticated but not a vendor - permission denied
            (True, False),
            # User is authenticated and is a vendor - has permission
            (True, True),
        ],
    )
    async def test_is_vendor(
        self, db_connected_protocol, is_authenticated, is_vendor
    ):
        request = make_mocked_request('GET', '/')
        view = Mock()

        if is_authenticated:
            request['account'] = await self._get_account(
                db_connected_protocol, is_vendor
            )

        has_permission = await IsVendor().has_permission(request, view)
        assert has_permission.is_allowed == is_vendor
        assert has_permission.error == ApiAccessError
        assert has_permission.error_type == exceptions.ErrorTypes.GENERAL


@pytest.mark.asyncio
class TestCanDeleteAvatar:
    @staticmethod
    async def _get_account(conn):
        account = await conn.fetchrow(
            """
            select * from account order by random() limit 1;
            """,
        )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'can_delete',
        [
            # User can delete own avatar
            True,
            # User can not delete the avatar of another user
            False,
        ],
    )
    async def test_can_delete_avatar(self, db_protocol_rollback, can_delete):
        conn = db_protocol_rollback.connection

        account = await self._get_account(conn)

        request = make_mocked_request(
            'GET',
            '/',
            match_info={
                'account_id': str(account.account_id)
                if can_delete
                else '999999'
            },
        )
        view = Mock()

        request['account'] = account

        has_permission = await CanDeleteAvatar().has_permission(request, view)
        assert has_permission.is_allowed == can_delete
        assert has_permission.error == ApiAccessError


@pytest.mark.asyncio
class TestIsVenueHiddenWhenUnpublished:
    @staticmethod
    async def _get_venue_id(db_protocol_rollback, is_activated):
        conn = db_protocol_rollback.connection

        venue_id = await conn.fetchval(
            """
            select  v.venue_id
            from    venue v
            join    organisation o on v.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            where   v.is_active = $1
            order by random()
            limit   1;
            """,
            is_activated,
        )
        assert venue_id
        return venue_id

    @staticmethod
    async def _get_account(db_protocol_rollback, is_owner, venue_id):
        conn = db_protocol_rollback.connection

        organisation_id = await conn.fetchval(
            """
            select organisation_id from venue where venue_id = $1;
            """,
            venue_id,
        )
        assert organisation_id

        if is_owner:
            account = await conn.fetchrow(
                """
                select a.*
                from account a
                join account_organisation_role aor on aor.account_id = a.account_id
                where aor.organisation_id = $1;
                """,
                organisation_id,
            )
        else:
            account = await conn.fetchrow(
                """
                select a.*
                from account a
                join account_organisation_role aor on aor.account_id = a.account_id
                where aor.organisation_id != $1;
                """,
                organisation_id,
            )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'is_owner,is_activated,is_allowed',
        [
            # User is not owner and venue is activated - has permission
            (False, True, True),
            # User is owner and venue is activated - has permission
            (True, True, True),
            # User is owner and venue is deactivated - has permission
            (True, False, True),
            # User is not owner and venue is deactivated - permission denied
            (False, False, False),
        ],
    )
    async def test_is_venue_hidden_when_unpublished(
        self,
        db_connected_protocol,
        db_protocol_rollback,
        is_owner,
        is_activated,
        is_allowed,
    ):
        venue_id = await self._get_venue_id(db_protocol_rollback, is_activated)

        request = make_mocked_request(
            'GET', '/', match_info={'venue_id': venue_id}
        )
        request.app['pool'] = db_connected_protocol.connection
        view = Mock()

        request['account'] = await self._get_account(
            db_protocol_rollback, is_owner, venue_id
        )

        has_permission = await HideVenueWhenUnpublished().has_permission(
            request, view
        )
        assert has_permission.is_allowed == is_allowed
        assert has_permission.error == NotFoundError


@pytest.mark.asyncio
class TestIsSpaceHiddenWhenUnpublished:
    @staticmethod
    async def _get_space_id(db_protocol_rollback, is_activated):
        conn = db_protocol_rollback.connection

        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            where   s.is_active = $1
            order by random()
            limit   1;
            """,
            is_activated,
        )
        assert space_id
        return space_id

    @staticmethod
    async def _get_account(db_protocol_rollback, is_owner, space_id):
        conn = db_protocol_rollback.connection

        organisation_id = await conn.fetchval(
            """
            select  o.organisation_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            where   s.space_id = $1;
            """,
            space_id,
        )
        assert organisation_id

        if is_owner:
            account = await conn.fetchrow(
                """
                select a.*
                from account a
                join account_organisation_role aor on aor.account_id = a.account_id
                where aor.organisation_id = $1;
                """,
                organisation_id,
            )
        else:
            account = await conn.fetchrow(
                """
                select a.*
                from account a
                join account_organisation_role aor on aor.account_id = a.account_id
                where aor.organisation_id != $1;
                """,
                organisation_id,
            )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'is_owner,is_activated,is_allowed',
        [
            # User is not owner and space is activated - has permission
            (False, True, True),
            # User is owner and space is activated - has permission
            (True, True, True),
            # User is owner and space is deactivated - has permission
            (True, False, True),
            # User is not owner and space is deactivated - permission denied
            (False, False, False),
        ],
    )
    async def test_is_space_hidden_when_unpublished(
        self,
        db_connected_protocol,
        db_protocol_rollback,
        is_owner,
        is_activated,
        is_allowed,
    ):
        space_id = await self._get_space_id(db_protocol_rollback, is_activated)

        request = make_mocked_request(
            'GET', '/', match_info={'space_id': space_id}
        )
        request.app['pool'] = db_connected_protocol.connection
        view = Mock()

        request['account'] = await self._get_account(
            db_protocol_rollback, is_owner, space_id
        )

        has_permission = await HideSpaceWhenUnpublished().has_permission(
            request, view
        )
        assert has_permission.is_allowed == is_allowed
        assert has_permission.error == NotFoundError


@pytest.mark.asyncio
class TestIsInstanceHiddenWhenUnpublished:
    @staticmethod
    async def _get_slug(db_protocol_rollback, is_activated, is_space):
        conn = db_protocol_rollback.connection

        if is_space:
            slug = await conn.fetchval(
                """
                select  s.space_url
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                where   s.is_active = $1
                order   by random()
                limit 1;
                """,
                is_activated,
            )
        else:
            slug = await conn.fetchval(
                """
                select  v.venue_url
                from    venue v
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                where   v.is_active = $1
                order   by random()
                limit 1;
                """,
                is_activated,
            )
        assert slug
        return slug

    @staticmethod
    async def _get_account(db_protocol_rollback, is_owner, slug):
        conn = db_protocol_rollback.connection

        organisation_id_by_space = await conn.fetchval(
            """
            select  v.organisation_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            where   s.space_url = $1;
            """,
            slug,
        )

        organisation_id_by_venue = await conn.fetchval(
            """
            select  v.organisation_id
            from    venue v
            where   v.venue_url = $1;
            """,
            slug,
        )

        organisation_id = organisation_id_by_space or organisation_id_by_venue
        assert organisation_id

        if is_owner:
            account = await conn.fetchrow(
                """
                select a.*
                from account a
                join account_organisation_role aor on aor.account_id = a.account_id
                where aor.organisation_id = $1;
                """,
                organisation_id,
            )
        else:
            account = await conn.fetchrow(
                """
                select a.*
                from account a
                join account_organisation_role aor on aor.account_id = a.account_id
                where aor.organisation_id != $1;
                """,
                organisation_id,
            )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'is_owner,is_activated,is_allowed,is_space',
        [
            # User is not owner and space is activated - has permission
            (False, True, True, True),
            # User is owner and space is activated - has permission
            (True, True, True, True),
            # User is owner and space is deactivated - has permission
            (True, False, True, True),
            # User is not owner and space is deactivated - permission denied
            (False, False, False, True),
            # User is not owner and venue is activated - has permission
            (False, True, True, False),
            # User is owner and venue is activated - has permission
            (True, True, True, False),
            # User is owner and venue is deactivated - has permission
            (True, False, True, False),
            # User is not owner and venue is deactivated - permission denied
            (False, False, False, False),
        ],
    )
    async def test_is_instance_hidden_when_unpublished(
        self,
        db_connected_protocol,
        db_protocol_rollback,
        is_owner,
        is_activated,
        is_allowed,
        is_space,
    ):
        slug = await self._get_slug(
            db_protocol_rollback, is_activated, is_space
        )

        def _json():
            return {'slug': slug}

        request = make_mocked_request('POST', '/')
        request.json = make_mocked_coro(_json())
        request.app['pool'] = db_connected_protocol.connection
        view = Mock()

        request['account'] = await self._get_account(
            db_protocol_rollback, is_owner, slug
        )

        has_permission = (
            await IsInstanceHiddenWhenUnpublished().has_permission(
                request, view
            )
        )
        assert has_permission.is_allowed == is_allowed
        assert has_permission.error == NotFoundError


@pytest.mark.asyncio
class TestIsCollectionOwner:
    @staticmethod
    async def _get_collection_id(conn):
        collection_id = await conn.fetchval(
            """
            select  c.collection_id
            from    collection c
            join    rel_organisation_collection roc on c.collection_id = roc.collection_id
            join    organisation o on roc.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            order by random()
            limit   1;
            """
        )
        assert collection_id
        return collection_id

    @staticmethod
    async def _get_account(conn, is_vendor, collection_id):
        if is_vendor:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                join    account_organisation_role aor on aor.account_id = a.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    rel_organisation_collection roc on o.organisation_id = roc.organisation_id
                join    collection c on roc.collection_id = c.collection_id
                where   c.collection_id = $1;
                """,
                collection_id,
            )
        else:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                left join account_organisation_role aor on aor.account_id = a.account_id
                where   aor.account_id is null
                order by random()
                limit   1;
                """
            )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'is_vendor,is_get_request,has_collection_id',
        [
            (True, True, True),
            (True, False, True),
            (True, False, False),
            (False, True, True),
        ],
    )
    async def test_is_collection_owner(
        self,
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        is_vendor,
        is_get_request,
        has_collection_id,
    ):
        conn = db_protocol_rollback.connection

        collection_id = await self._get_collection_id(conn)

        request = make_mocked_request(
            'GET',
            '/',
            match_info={
                'collection_id': collection_id if has_collection_id else None
            },
        )

        if not is_get_request:

            def _post():
                return {'collection_id': collection_id}

            request = make_mocked_request('POST', '/')
            request.json = make_mocked_coro(_post())

        request.app['pool'] = db_connected_protocol.connection
        view = Mock()

        request['account'] = await self._get_account(
            conn, is_vendor, collection_id
        )

        has_permission = await IsCollectionOwner().has_permission(
            request, view
        )
        assert has_permission.is_allowed == is_vendor
        assert has_permission.error == NotFoundError


@pytest.mark.asyncio
class TestIsVenueOwner:
    @staticmethod
    async def _get_venue_id(conn):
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
        return venue_id

    @staticmethod
    async def _get_account(conn, is_vendor, venue_id):
        if is_vendor:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                join    account_organisation_role aor on aor.account_id = a.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    venue v on o.organisation_id = v.organisation_id
                where   v.venue_id = $1;
                """,
                venue_id,
            )
        else:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                left join account_organisation_role aor on aor.account_id = a.account_id
                where   aor.account_id is null
                order by random()
                limit   1;
                """
            )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'is_vendor,is_get_request,has_venue_id',
        [
            (True, True, True),
            (True, False, True),
            (True, False, False),
            (False, True, True),
        ],
    )
    async def test_is_venue_owner(
        self,
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        is_vendor,
        is_get_request,
        has_venue_id,
    ):
        conn = db_protocol_rollback.connection

        venue_id = await self._get_venue_id(conn)

        request = make_mocked_request(
            'GET',
            '/',
            match_info={'venue_id': venue_id if has_venue_id else None},
        )

        if not is_get_request:

            def _post():
                return {'venue_id': venue_id}

            request = make_mocked_request('POST', '/')
            request.json = make_mocked_coro(_post())

        request.app['pool'] = db_connected_protocol.connection
        view = Mock()

        request['account'] = await self._get_account(conn, is_vendor, venue_id)

        has_permission = await IsVenueOwner().has_permission(request, view)
        assert has_permission.is_allowed == is_vendor
        assert has_permission.error == NotFoundError


@pytest.mark.asyncio
class TestIsSpaceOwner:
    @staticmethod
    async def _get_space_id(conn):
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
        return space_id

    @staticmethod
    async def _get_account(conn, is_vendor, space_id):
        if is_vendor:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                join    account_organisation_role aor on aor.account_id = a.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    venue v on o.organisation_id = v.organisation_id
                join    "space" s on v.venue_id = s.venue_id
                where   s.space_id = $1;
                """,
                space_id,
            )
        else:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                left join account_organisation_role aor on aor.account_id = a.account_id
                where   aor.account_id is null
                order by random()
                limit   1;
                """
            )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'is_vendor,is_get_request,has_space_id',
        [
            (True, True, True),
            (True, False, True),
            (True, False, False),
            (False, True, True),
        ],
    )
    async def test_is_space_owner(
        self,
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        is_vendor,
        is_get_request,
        has_space_id,
    ):
        conn = db_protocol_rollback.connection

        space_id = await self._get_space_id(conn)

        request = make_mocked_request(
            'GET',
            '/',
            match_info={'space_id': space_id if has_space_id else None},
        )

        if not is_get_request:

            def _post():
                return {'space_id': space_id}

            request = make_mocked_request('POST', '/')
            request.json = make_mocked_coro(_post())

        request.app['pool'] = db_connected_protocol.connection
        view = Mock()

        request['account'] = await self._get_account(conn, is_vendor, space_id)

        has_permission = await IsSpaceOwner().has_permission(request, view)
        assert has_permission.is_allowed == is_vendor
        assert has_permission.error == NotFoundError
