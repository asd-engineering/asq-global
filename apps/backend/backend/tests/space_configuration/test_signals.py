"""
backend.tests.space_configuration.test_signals
"""

import pytest

from backend.apps.base.protocols import (
    OutroProtocol,
    GraphOutroProtocol,
)
from backend.apps.configuration.types import ConfigurationTypes
from backend.apps.space_configuration.models import SpaceConfigurationModel
from backend.apps.space_configuration.signals.listed_ import Listed_
from backend.apps.space_configuration.signals.bulk_created import BulkCreated
from backend.apps.space_configuration.signals.bulk_updated import BulkUpdated
from backend.apps.space_configuration.signals.listed import Listed
from backend.apps.space_configuration.signals.bulk_created_ import BulkCreated_
from backend.apps.space_configuration.stores.protocols import (
    SpaceConfigurationsProtocol,
)


@pytest.mark.asyncio
class TestSignals:
    space_configuration_record = {
        'space_id': 1,
        'configuration_id': 1,
        'is_default': False,
        'configuration_price': 10.0,
        'min_guests': 1,
        'max_guests': 50,
        'configuration_type': ConfigurationTypes.U_SHAPE,
    }

    def _get_space_configurations_protocol(self):
        return SpaceConfigurationsProtocol(
            space_configurations=[
                SpaceConfigurationModel(**self.space_configuration_record)
            ]
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (
                BulkCreated_,
                '_get_space_configurations_protocol',
                OutroProtocol,
            ),
            (
                BulkCreated,
                '_get_space_configurations_protocol',
                GraphOutroProtocol,
            ),
            (
                BulkUpdated,
                '_get_space_configurations_protocol',
                OutroProtocol,
            ),
            (Listed_, '_get_space_configurations_protocol', OutroProtocol),
            (
                Listed,
                '_get_space_configurations_protocol',
                GraphOutroProtocol,
            ),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert hasattr(result, 'is_ready')
        assert result.is_ready
