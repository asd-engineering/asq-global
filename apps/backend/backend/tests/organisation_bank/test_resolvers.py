"""
backend.tests.organisation_bank.test_resolvers
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.organisation_bank import IBAN, BANK_ASCRIPTION


@pytest.mark.asyncio
class TestSpecificOrganisationBankInfo(GQLReadingMixin):
    GQL_FILE_PATH = (
        'tests/organisation_bank/queries/specific_organisation_bank_info.gql'
    )

    @staticmethod
    async def _account_with_organisation(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            account = await conn.fetchrow(
                """
                select  a.*, r.role_type, o.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    role r on aor.role_id = r.role_id
                join    organisation o on aor.organisation_id = o.organisation_id
                left join organisation_bank ob on o.organisation_id = ob.organisation_id
                where   r.role_type = 'OWNER'
                and     ob.organisation_id is null
                order by random()
                limit   1;
                """
            )
        assert account
        return AccountModel(**account)

    @staticmethod
    async def _update_organisation_name(
        db_connected_protocol, organisation_id
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            updated_organisation = await conn.fetchrow(
                """
                update      organisation o
                set         organisation_name = $1
                where       o.organisation_id = $2
                returning   o.*;
                """,
                BANK_ASCRIPTION,
                organisation_id,
            )
            assert updated_organisation['organisation_name'] == BANK_ASCRIPTION

    @pytest.mark.asyncio
    async def test_specific_organisation_bank_info_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
    ):
        account_with_organisation = await self._account_with_organisation(
            db_connected_protocol
        )
        organisation_id = account_with_organisation.organisation_id
        await self._update_organisation_name(
            db_connected_protocol, organisation_id
        )

        # Set up request object with account record
        ttftt_engine_context['req']['account'] = account_with_organisation
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'bank_ascription': BANK_ASCRIPTION, 'iban': IBAN},
        )
        assert result.get('errors') is None
        assert result.get('data').get('specific_organisation_bank_info')
        assert (
            result['data']['specific_organisation_bank_info'][
                'bank_ascription'
            ]
            == BANK_ASCRIPTION
        )


@pytest.mark.asyncio
class TestFetchIbanDetails(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/organisation_bank/queries/fetch_iban_details.gql'

    @staticmethod
    async def _account_with_organisation(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            account = await conn.fetchrow(
                """
                select  a.*, r.role_type, o.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    role r on aor.role_id = r.role_id
                join    organisation o on aor.organisation_id = o.organisation_id
                where   r.role_type = 'OWNER'
                order by random()
                limit   1;
                """
            )
        assert account
        return AccountModel(**account)

    @staticmethod
    async def _update_organisation_name(
        db_connected_protocol, organisation_id
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            updated_organisation = await conn.fetchrow(
                """
                update      organisation o
                set         organisation_name = $1
                where       o.organisation_id = $2
                returning   o.*;
                """,
                BANK_ASCRIPTION,
                organisation_id,
            )
        assert updated_organisation['organisation_name'] == BANK_ASCRIPTION

    @staticmethod
    async def _add_iban_details(db_connected_protocol, organisation_id):
        async with db_connected_protocol.connection.acquire() as conn:
            iban_details = await conn.fetchrow(
                """
                insert into organisation_bank(organisation_id, bank_ascription, iban, account_type, is_joined_account,
                                              country_name, is_active)
                values ($1, $2, 'NL59INGB0748545824', 'NATURAL_PERSON', true, 'Netherlands', true)
                returning *;
                """,
                organisation_id,
                BANK_ASCRIPTION,
            )
        assert iban_details['bank_ascription'] == BANK_ASCRIPTION
        assert iban_details['organisation_id'] == organisation_id

    @pytest.mark.asyncio
    async def test_fetch_iban_details_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
    ):
        account_with_organisation = await self._account_with_organisation(
            db_connected_protocol
        )
        organisation_id = account_with_organisation.organisation_id
        await self._update_organisation_name(
            db_connected_protocol, organisation_id
        )
        await self._add_iban_details(db_connected_protocol, organisation_id)

        # Set up request object with account record
        ttftt_engine_context['req']['account'] = account_with_organisation
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )
        assert result.get('errors') is None
        assert result.get('data').get('fetch_iban_details')
        assert (
            result['data']['fetch_iban_details']['bank_ascription']
            == BANK_ASCRIPTION
        )
