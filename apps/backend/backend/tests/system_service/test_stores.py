"""
backend.tests.system_service.test_stores
"""

import pytest

from backend.apps.system_service.stores.all_services import (
    AllSpaceServices,
    AllVenueServices,
)
from backend.apps.system_service.stores.protocols import SystemServicesProtocol


@pytest.mark.asyncio
class TestAllSystemServices:
    @pytest.mark.parametrize(
        'store_class', [AllVenueServices, AllSpaceServices]
    )
    async def test_all_system_services(
        self, db_protocol_rollback, store_class
    ):
        store = store_class()

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SystemServicesProtocol)
        assert result.system_services

        # https://asq.atlassian.net/browse/WM-2269
        if store_class == AllVenueServices:
            assert 'general_assistant' in (
                service.system_service_name
                for service in result.system_services
            )
