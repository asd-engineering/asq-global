"""
backend.tests.organisation_bank.test_stores
"""

import pytest
from aiohttp.test_utils import make_mocked_request
from pydantic import ValidationError

from backend.apps.account.models import AccountModel
from backend.apps.organisation_bank.stores.fetched_iban_details import (
    FetchedIbanDetails,
)
from backend.apps.organisation_bank.stores.protocols import (
    SpecificOrganisationBankDataProtocol,
)
from backend.apps.organisation_bank.stores.specific_organisation_bank_data import (
    SpecificOrganisationBankData,
)
from backend.apps.organisation_bank.validators.protocols import (
    ValidatedOrganisationBankFieldsProtocol,
    ValidatedPreviousRequestProtocol,
)
from backend.tests.conftest import not_raises
from backend.tests.organisation_bank import (
    IBAN,
    BANK_ASCRIPTION,
    BLUEM_TEST_IBAN,
)


@pytest.mark.asyncio
class TestFetchedIbanDetails:
    @staticmethod
    async def _get_account(conn):
        account = await conn.fetchrow(
            """
            with _selected_account as (
                select      a.*, r.role_type, aor.organisation_id
                from        account a
                join        account_organisation_role aor on a.account_id = aor.account_id
                join        "role" r on aor.role_id = r.role_id
                join        venue v on v.organisation_id = aor.organisation_id
                join        working_time wt on v.venue_id = wt.venue_id
                limit       1
            ),
            _updated_organisation_name as (
                update  organisation o
                set     organisation_name = $1
                from    _selected_account _sa
                where   o.organisation_id = _sa.organisation_id
            returning *
            )
            select sa.*
            from   _selected_account sa
            """,
            BANK_ASCRIPTION,
        )
        assert account
        return AccountModel(**account)

    @staticmethod
    async def _add_iban_details(conn, organisation_name, organisation_id):
        await conn.execute(
            """
            insert into organisation_bank(organisation_id, bank_ascription, iban, account_type, is_joined_account,
                                          country_name, is_active)
            values ($1, $2, 'NL59INGB0748545824', 'NATURAL_PERSON', $3, 'Netherlands', $4)
            """,
            organisation_id,
            organisation_name,
            True,
            True,
        )

    async def test_fetch_iban_details(self, db_protocol_rollback):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn)

        store = FetchedIbanDetails(request=req)
        store.input(db_protocol_rollback)
        assert store.is_active()

        await self._add_iban_details(
            conn,
            BANK_ASCRIPTION,
            req['account'].organisation_id,
        )

        result = await store.output()
        assert isinstance(result, SpecificOrganisationBankDataProtocol)
        assert result.organisation_bank_info
        assert result.organisation_bank_info.bank_ascription == BANK_ASCRIPTION


@pytest.mark.asyncio
class TestSpecificOrganisationBankData:
    @staticmethod
    async def _get_account(conn):
        # update random organisation with the specific name
        organisation_id = await conn.fetchval(
            """
            update  organisation org
            set     organisation_name = $1
            where   org.organisation_id = (
                        select  o.organisation_id
                        from    organisation o
                        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                        join    account a on aor.account_id = a.account_id
                        join    "role" r on aor.role_id = r.role_id
                        where   r.role_type = 'OWNER'::roletype
                        order by random()
                        limit 1
            )
            returning org.organisation_id;
            """,
            BANK_ASCRIPTION,
        )
        assert organisation_id

        # get the owner account
        owner = await conn.fetchrow(
            """
            select  a.*, aor.organisation_id, r.role_type
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    "role" r on aor.role_id = r.role_id
            where   o.organisation_id = $1
            and     r.role_type = 'OWNER'::roletype;
            """,
            organisation_id,
        )
        assert owner
        return AccountModel(**owner)

    @pytest.mark.parametrize(
        'fields,expected_error,expected_bank_ascription',
        [
            (
                {'bank_ascription': BANK_ASCRIPTION, 'iban': IBAN},
                not_raises(ValidationError),
                BANK_ASCRIPTION,
            ),
            (
                {'bank_ascription': BANK_ASCRIPTION, 'iban': BLUEM_TEST_IBAN},
                not_raises(ValidationError),
                BANK_ASCRIPTION,
            ),
        ],
    )
    async def test_specific_organisation_bank_info(
        self,
        db_protocol_rollback,
        fields,
        expected_error,
        expected_bank_ascription,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn)

        store = SpecificOrganisationBankData(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        previous_request_protocol = ValidatedPreviousRequestProtocol(
            is_exist=True
        )
        store.input(previous_request_protocol)
        assert not store.is_active()

        valid_fields_protocol = ValidatedOrganisationBankFieldsProtocol(
            bank_ascription=fields.get('bank_ascription'),
            iban=fields.get('iban'),
        )
        store.input(valid_fields_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, SpecificOrganisationBankDataProtocol)

            assert result.organisation_bank_info
            assert (
                result.organisation_bank_info.bank_ascription
                == expected_bank_ascription
            )
