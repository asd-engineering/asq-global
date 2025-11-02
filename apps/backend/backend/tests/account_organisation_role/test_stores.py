"""
backend.tests.account_organisation_role.test_stores
"""

import pytest

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.account_organisation.stores.created_account_organisation_role import (
    CreatedAccountOrganisationRole,
)
from backend.apps.account_organisation.stores.protocols import (
    AccountOrganisationRoleProtocol,
)
from backend.apps.organisation.models import OrganisationModel
from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.apps.organisation.types import OrganisationTypes
from backend.apps.role.models import RoleModel
from backend.apps.role.stores.protocols import RoleProtocol
from backend.main import settings
from backend.tests.conftest import not_raises
from backend.utils.exceptions import ConflictStateError


@pytest.mark.asyncio
class TestCreatedAccountOrganisationRole:
    @staticmethod
    async def _get_owner_role_protocol(db_protocol_rollback):
        conn = db_protocol_rollback.connection
        role = await conn.fetchrow(
            """
            select 		r.*
            from 		"role" r
            where		r.role_type = 'OWNER'
            order by    random();
            """
        )
        assert role
        return RoleProtocol(role=RoleModel(**role))

    @staticmethod
    async def _get_account_id_protocol(db_protocol_rollback, is_owner=True):
        conn = db_protocol_rollback.connection

        if is_owner:
            account_id = await conn.fetchval(
                """
                select      aor.account_id
                from        account_organisation_role aor
                join        "role" r on aor.role_id = r.role_id
                where       r.role_type = 'OWNER'
                order by    random()
                limit       1;
                """
            )
        else:
            account_id = await conn.fetchval(
                """
                select      a.account_id
                from        account a
                left join   account_organisation_role aor on a.account_id = aor.account_id
                where       aor.account_id is null
                order by    random()
                limit       1;
                """
            )
        assert account_id
        return ExtractedAccountIdProtocol(account_id=account_id)

    @staticmethod
    async def _get_created_organisation_protocol(db_protocol_rollback):
        conn = db_protocol_rollback.connection
        organisation_id = await conn.fetchval(
            """
            select organisation_id from organisation order by random() limit 1;
            """
        )
        assert organisation_id

        record = {
            'organisation_id': organisation_id,
            'organisation_type': OrganisationTypes.PUBLIC.value,
            'organisation_name': 'Org name',
            'coc': '75224421',
            'coc_geo_id': 1,
            'address': 'Address',
            'vat_number': 'NL858786692B01',
            'vat_rate': 21,
            'is_finance_coc_geo': False,
            'finance_geo_id': 1,
            'finance_address': 'Address',
            'finance_email': 'finance_email@email.com',
            'service_fee': settings.DEFAULT_SERVICE_FEE_RATE,
            'account_id': 1,
        }
        return OrganisationProtocol(organisation=OrganisationModel(**record))

    @pytest.mark.parametrize(
        'is_owner,expected_error',
        [
            # Account is not an owner yet
            (False, not_raises(ConflictStateError)),
            # Account is already an organisation owner
            (True, pytest.raises(ConflictStateError)),
        ],
    )
    async def test_created_account_organisation_role(
        self, db_protocol_rollback, is_owner, expected_error
    ):
        created_account_organisation_role = CreatedAccountOrganisationRole()

        created_account_organisation_role.input(db_protocol_rollback)
        assert not created_account_organisation_role.is_active()

        owner_role_protocol = await self._get_owner_role_protocol(
            db_protocol_rollback
        )
        created_account_organisation_role.input(owner_role_protocol)
        assert not created_account_organisation_role.is_active()

        created_organisation_protocol = (
            await self._get_created_organisation_protocol(db_protocol_rollback)
        )
        created_account_organisation_role.input(created_organisation_protocol)
        assert not created_account_organisation_role.is_active()

        account_id_protocol = await self._get_account_id_protocol(
            db_protocol_rollback, is_owner
        )
        created_account_organisation_role.input(account_id_protocol)
        assert created_account_organisation_role.is_active()

        with expected_error:
            result = await created_account_organisation_role.output()
            assert isinstance(result, AccountOrganisationRoleProtocol)
            assert result.account_organisation_role
