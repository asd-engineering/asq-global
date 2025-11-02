"""
backend.tests.configuration.test_stores
"""

import pytest

from backend.apps.configuration.stores.all_configurations import (
    AllConfigurations,
)
from backend.apps.configuration.stores.protocols import ConfigurationsProtocol


@pytest.mark.asyncio
class TestAllConfigurations:
    async def test_output_success(self, db_connected_protocol):
        all_configurations = AllConfigurations()

        all_configurations.input(db_connected_protocol)
        assert all_configurations.is_active()

        result = await all_configurations.output()

        assert isinstance(result, ConfigurationsProtocol)
        assert result.configurations
