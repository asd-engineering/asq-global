"""
backend.tests.organisation_bank.test_validators
"""

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.account.models import AccountModel
from backend.apps.organisation_bank.extractors.protocols import (
    ExtractedOrganisationBankFieldsProtocol,
)
from backend.apps.organisation_bank.validators.protocols import (
    ValidatedOrganisationBankFieldsProtocol,
    ValidatedPreviousRequestProtocol,
)
from backend.apps.organisation_bank.validators.validated_organisation_bank_fields import (
    ValidatedOrganisationBankFields,
)
from backend.apps.organisation_bank.validators.validated_previous_request import (
    ValidatedPreviousRequest,
)
from backend.tests.conftest import not_raises
from backend.tests.organisation_bank import (
    IBAN,
    BANK_ASCRIPTION,
)
from backend.utils.exceptions import RequestDataError


@pytest.mark.asyncio
class TestValidatedOrganisationBankFields:
    @staticmethod
    async def _get_account(conn):
        account = await conn.fetchrow(
            """
            with _selected_account as (
                select  a.*, r.role_type, o.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    role r on aor.role_id = r.role_id
                join    organisation o on aor.organisation_id = o.organisation_id
                where   r.role_type = 'OWNER'
                order by random()
                limit   1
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

    @pytest.mark.parametrize(
        'fields,expected_error',
        [
            (
                {'bank_ascription': BANK_ASCRIPTION, 'iban': IBAN},
                not_raises(Exception),
            ),
            (
                {'bank_ascription': 'ASQ'},
                pytest.raises(RequestDataError),
            ),
            # (
            #     {'bank_ascription': 'Incorrect', 'iban': IBAN},
            #     pytest.raises(RequestDataError),
            # ),
            (
                {
                    'bank_ascription': BANK_ASCRIPTION,
                    'iban': 'Incorrect IBAN',
                },
                pytest.raises(RequestDataError),
            ),
        ],
    )
    async def test_valid_organisation_bank_fields(
        self,
        db_protocol_rollback,
        fields,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn)

        validator = ValidatedOrganisationBankFields(request=req)

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        with expected_error:
            extracted_organisation_bank_fields_protocol = (
                ExtractedOrganisationBankFieldsProtocol(
                    bank_ascription=fields.get('bank_ascription'),
                    iban=fields.get('iban'),
                )
            )
            validator.input(extracted_organisation_bank_fields_protocol)
            assert validator.is_active()

            result = await validator.output()
            # ToDo: Re-enable once we fixed IBAN validation
            assert isinstance(result, ValidatedOrganisationBankFieldsProtocol)


@pytest.mark.asyncio
class TestValidatedPreviousRequest:
    @staticmethod
    async def _get_account(conn):
        account = await conn.fetchrow(
            """
            with _selected_account as (
                select  a.*, r.role_type, o.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    role r on aor.role_id = r.role_id
                join    organisation o on aor.organisation_id = o.organisation_id
                where   r.role_type = 'OWNER'
                order by random()
                limit   1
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
    async def _make_preparations(conn, test_case, organisation_id):
        if test_case == 'has_valid_bank_ascription':
            # make sure there is no record in the database with such a bank ascription
            await conn.execute(
                """
                delete from organisation_bank where bank_ascription = $1;
                """,
                BANK_ASCRIPTION,
            )
        else:
            # make sure there is a record with such back ascription name
            await conn.execute(
                """
                with selected_random_record as (
                    select * from organisation_bank order by random() limit 1
                )
                update  organisation_bank ob
                set     bank_ascription = $1
                ,       is_active = true
                ,       organisation_id = $2
                from    selected_random_record srr
                where   ob.organisation_bank_id = srr.organisation_bank_id;
                """,
                BANK_ASCRIPTION,
                organisation_id,
            )

    # @pytest.mark.parametrize(
    #     'fields,expected_error',
    #     [
    #         (
    #             {'bank_ascription': BANK_ASCRIPTION, 'iban': IBAN},
    #             not_raises(Exception),
    #         ),
    #     ],
    # )
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('has_valid_bank_ascription', not_raises(Exception)),
            ('has_invalid_bank_ascription', pytest.raises(RequestDataError)),
        ],
    )
    async def test_valid_organisation_bank_fields(
        self,
        db_protocol_rollback,
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        account = await self._get_account(conn)
        organisation_id = account.organisation_id
        req['account'] = account

        # prepare database
        await self._make_preparations(conn, test_case, organisation_id)

        validator = ValidatedPreviousRequest(request=req)

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        extracted_fields_protocol = ExtractedOrganisationBankFieldsProtocol(
            bank_ascription=BANK_ASCRIPTION,
            iban=IBAN,
        )
        validator.input(extracted_fields_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            # ToDo: Re-enable once we fixed IBAN validation
            assert isinstance(result, ValidatedPreviousRequestProtocol)
