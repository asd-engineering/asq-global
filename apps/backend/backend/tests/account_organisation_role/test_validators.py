"""
backend.tests.account_organisation_role.test_validators
"""

import pytest

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.account_organisation.validators.unique_ownership import (
    UniqueOwnership,
)
from backend.apps.account_organisation.validators.protocols import (
    UniqueOwnershipProtocol,
)
from backend.apps.role.models import RoleModel
from backend.apps.role.stores.protocols import RoleProtocol
from backend.tests.conftest import not_raises
from backend.utils.exceptions import ConflictStateError


@pytest.mark.asyncio
class TestUniqueOwnership:
    @staticmethod
    async def _get_owner_role_protocol(conn):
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
    async def _get_account_id_protocol(conn, is_owner=True):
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

    @pytest.mark.parametrize(
        'is_owner,expected_error',
        [
            (False, not_raises(ConflictStateError)),
            (True, pytest.raises(ConflictStateError)),
        ],
    )
    async def test_unique_ownership(
        self, db_protocol_rollback, is_owner, expected_error
    ):
        conn = db_protocol_rollback.connection

        validator = UniqueOwnership()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        account_id_protocol = await self._get_account_id_protocol(
            conn, is_owner
        )
        validator.input(account_id_protocol)
        assert not validator.is_active()

        owner_role_protocol = await self._get_owner_role_protocol(conn)
        validator.input(owner_role_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, UniqueOwnershipProtocol)
            assert result.is_allowed
