"""
backend.tests.configuration.test_signals
"""

import pytest

from backend.apps.base.protocols import OutroProtocol
from backend.apps.configuration.types import ConfigurationTypes
from backend.apps.configuration.models import ConfigurationModel
from backend.apps.configuration.signals.listed import Listed
from backend.apps.configuration.stores.protocols import ConfigurationsProtocol


@pytest.mark.asyncio
class TestListed:
    @staticmethod
    def _get_all_configurations_protocol():
        record = {
            'configuration_id': 1,
            'configuration_type': ConfigurationTypes.BLOCK,
        }
        record = ConfigurationModel.model_validate(record)
        return ConfigurationsProtocol(configurations=[record])

    async def test_output_success(self):
        listed = Listed()
        listed.input(self._get_all_configurations_protocol())
        assert listed.is_active()
        result = await listed.output()
        assert isinstance(result, OutroProtocol)
        assert result.is_ready
        assert result.response.status == 200
