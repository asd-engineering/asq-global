"""
backend.tests.role.test_stores
"""

import pytest

from backend.apps.role.stores.owner_role import OwnerRole
from backend.apps.role.stores.protocols import RoleProtocol


@pytest.mark.asyncio
class TestOwnerRole:
    async def test_owner_role(self, db_protocol_rollback):
        owner_role = OwnerRole()

        owner_role.input(db_protocol_rollback)
        assert owner_role.is_active()

        result = await owner_role.output()

        assert isinstance(result, RoleProtocol)
        assert result.role
