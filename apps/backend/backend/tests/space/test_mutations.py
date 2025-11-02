"""
backend.tests.space.test_mutations
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.account.types import LocaleType
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.conftest import not_raises


@pytest.mark.asyncio
class TestRemoveSpaceFromFavorites(GQLReadingMixin):
    """
    Test for the `favor_space` mutation
    """

    GQL_FILE_PATH = 'tests/space/queries/remove_space_from_favorites.gql'

    @staticmethod
    async def _get_account(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            account = await conn.fetchrow(
                """
                select * from account limit   1;
                """
            )
        assert account is not None
        return account

    @staticmethod
    async def _setup_account_favorites(
        db_connected_protocol, account_id, is_favorite
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            space_id = await conn.fetchval(
                """
                select      s.space_id
                from        "space" s
                left join   rel_account_favorite_space fs on s.space_id = fs.space_id
                where       fs.space_id is null
                order       by random()
                limit       1;
                """
            )
            assert space_id

            if is_favorite:
                await conn.fetchval(
                    """
                    insert into rel_account_favorite_space(account_id, space_id)
                    values ($1, $2)
                    on conflict do nothing;
                    """,
                    account_id,
                    space_id,
                )
        return space_id

    @staticmethod
    async def _get_account_favorites_len(db_connected_protocol, account_id):
        async with db_connected_protocol.connection.acquire() as conn:
            favorites_len = await conn.fetchval(
                """
                select  count(1)
                from    rel_account_favorite_space
                where   account_id = $1
                """,
                account_id,
            )
        assert favorites_len is not None
        return favorites_len

    @pytest.mark.parametrize(
        'is_space_favorite,is_error_expected,expected_len',
        [
            # Space is already favorite
            (True, False, 1),
            # Space is not in favorites
            (False, True, 0),
        ],
    )
    async def test_mutation_success(
        self,
        ttftt_engine,
        ttftt_engine_context,
        db_connected_protocol,
        is_space_favorite,
        is_error_expected,
        expected_len,
    ):
        # get the account
        account = await self._get_account(db_connected_protocol)

        # Set up request object with account record
        ttftt_engine_context['req']['account'] = AccountModel(**account)

        # Setup the account favorite
        account_id = account.get('account_id')

        space_id = await self._setup_account_favorites(
            db_connected_protocol,
            account_id=account_id,
            is_favorite=is_space_favorite,
        )

        initial_favorite_spaces_count = await self._get_account_favorites_len(
            db_connected_protocol, account_id
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'space_id': space_id},
        )

        assert bool(result.get('errors')) == is_error_expected

        current_favorite_spaces_count = await self._get_account_favorites_len(
            db_connected_protocol, account_id
        )

        # Checks the number of the `rel_account_favorite_space` records has been decreased by 1
        assert (
            initial_favorite_spaces_count - current_favorite_spaces_count
            == expected_len
        )


@pytest.mark.asyncio
class TestManageSpacesAvailability(GQLReadingMixin):
    """
    Test for the `manage_spaces_availability` mutation
    """

    @staticmethod
    async def _get_account_with_spaces(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                join    account_organisation_role aor using (account_id)
                join    venue v using(organisation_id)
                join    "space" s using(venue_id)
                limit   1;
                """
            )
            assert account
        return AccountModel(**account)

    @staticmethod
    async def _get_spaces_ids(db_connected_protocol, account_id):
        async with db_connected_protocol.connection.acquire() as conn:
            spaces_ids = await conn.fetch(
                """
                select  s.space_id
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                where   aor.account_id = $1
                limit   3;
                """,
                account_id,
            )
            assert spaces_ids
        return [row.get('space_id') for row in spaces_ids]

    GQL_FILE_PATH = 'tests/space/queries/manage_spaces_availability.gql'

    @pytest.mark.parametrize(
        'is_owner,is_error_expected,possible_error',
        [
            # Owner of the spaces
            (
                True,
                False,
                not_raises(Exception),
            ),
            # Not the owner of the spaces
            (
                False,
                True,
                pytest.raises(TypeError),
            ),
        ],
    )
    async def test_query_success(
        self,
        db_connected_protocol,
        ttftt_engine,
        ttftt_engine_context,
        is_owner,
        is_error_expected,
        possible_error,
    ):
        # Set up request object with account record
        account = await self._get_account_with_spaces(db_connected_protocol)
        ttftt_engine_context['req']['account'] = account
        account_id = account.account_id

        space_ids = [29, 1, 18]
        if is_owner:
            space_ids = await self._get_spaces_ids(
                db_connected_protocol, account_id
            )

        variables = {
            'input': {
                'spaces_ids': space_ids,
                'slot_from': '2020-05-16 10:00',
                'slot_to': '2020-05-16 15:00',
                'is_opened': True,
                'is_month': True,
            }
        }
        result = await ttftt_engine.execute(
            self._read_gql(), context=ttftt_engine_context, variables=variables
        )

        assert bool(result['data']) != is_error_expected
        assert bool(result.get('errors')) == is_error_expected

        with possible_error:
            assert isinstance(
                result['data']['manage_spaces_availability'], list
            )


@pytest.mark.asyncio
class TestCreateSpace(GQLReadingMixin):
    """
    Test for the `create_space` mutation
    """

    GQL_FILE_PATH = 'tests/space/queries/create_space.gql'

    @pytest.mark.parametrize(
        'categories_ids,is_equal,expected_error,expected_len',
        [
            # Valid space and space categories fields
            (
                [1, 2],
                True,
                not_raises(TypeError),
                2,
            ),
            # Valid space fields but not valid categories fields;
            # Both transactions must be rolled back
            ([888888, 999999], False, pytest.raises(TypeError), 0),
        ],
    )
    async def test_create_space(
        self,
        categories_ids,
        is_equal,
        expected_error,
        expected_len,
        ttftt_engine,
        ttftt_engine_context,
        db_connected_protocol,
    ):
        pool = db_connected_protocol.connection

        async with pool.acquire() as conn:
            # Get owner account
            owner_with_venue = await conn.fetchrow(
                '''
                select  a.*, v.venue_id
                from    account a
                join    account_organisation_role aor using(account_id)
                join    organisation o using(organisation_id)
                join    venue v using(organisation_id)
                limit   1;
                '''
            )
            assert owner_with_venue is not None
            owner_with_venue = dict(owner_with_venue)
            venue_id = owner_with_venue.pop('venue_id')
            assert venue_id is not None

            initial_spaces_number = await conn.fetchval(
                '''
                select count(1)
                from "space";
                '''
            )

        # Set up request object with account record
        ttftt_engine_context['req']['account'] = AccountModel(
            **owner_with_venue
        )

        with expected_error:
            result = await ttftt_engine.execute(
                self._read_gql(),
                context=ttftt_engine_context,
                variables={
                    'venue_id': venue_id,
                    'first_category_id': categories_ids[0],
                    'second_category_id': categories_ids[1],
                },
            )

            async with pool.acquire() as conn:
                new_spaces_number = await conn.fetchval(
                    '''
                    select count(1)
                    from "space";
                    '''
                )

            assert (initial_spaces_number != new_spaces_number) == is_equal
            assert (new_spaces_number == initial_spaces_number + 1) == is_equal

            space = result['data']['create_space']
            space_id = space['space_id']
            assert bool(space_id) == is_equal
            assert isinstance(space, dict) == is_equal

            space_categories = result['data']['bulk_create_space_categories']
            space_category_id = space_categories[0]['category_id']

            assert bool(space_category_id) == is_equal
            assert isinstance(space_categories, list) == is_equal

            async with pool.acquire() as conn:
                # Check the space record has been successfully created in the
                # database
                created_space = await conn.fetchrow(
                    '''
                    select   *
                    from     "space"
                    order by ts_created desc
                    limit    1;
                    '''
                )
                assert created_space is not None
                assert space_id == created_space.get('space_id')

                # Check the space categories records have been successfully
                # created in the database
                created_categories = await conn.fetch(
                    '''
                    select *
                    from space_category
                    where space_id = $1;
                    ''',
                    space_id,
                )
                assert created_categories is not None
                assert len(created_categories) == expected_len


@pytest.mark.asyncio
class TestUpdateSpaceSeoMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/space/queries/update_space_seo.gql'

    @pytest.mark.parametrize(
        'test_case',
        ['user_is_admin', 'user_is_not_admin'],
    )
    async def test_update_space_seo_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        account_protocol,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        test_case,
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            # get random space ID
            space_id = await conn.fetchval(
                """
                select space_id from "space" order by random() limit 1;
                """
            )
            assert space_id

        account_protocol.account.is_admin = test_case == 'user_is_admin'

        # set request account
        req = ttftt_engine_context['req']
        req['account'] = account_protocol.account
        ttftt_engine_context['req'] = req

        valid_text = 'Test text'

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={
                'input': {
                    'space_id': space_id,
                    'h2': valid_text,
                    'h1': valid_text,
                    'description': valid_text,
                    'locale': LocaleType.NL,
                }
            },
            context=ttftt_engine_context,
        )

        if test_case == 'user_is_admin':
            assert result['data']['update_space_seo']['h2'] == valid_text
            assert result['data']['update_space_seo']['h1'] == valid_text
            assert (
                result['data']['update_space_seo']['description'] == valid_text
            )
        else:
            assert not result['data']
            assert result['errors']
