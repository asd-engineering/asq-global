"""
backend.tests.label.test_stores
"""

import pytest

from backend.apps.label.stores.all_labels import AllLabels
from backend.apps.label.stores.protocols import LabelsProtocol


@pytest.mark.asyncio
class TestAllLabels:
    async def test_output_success(self, db_protocol_rollback):
        all_labels = AllLabels()

        all_labels.input(db_protocol_rollback)
        assert all_labels.is_active()

        result = await all_labels.output()
        assert isinstance(result, LabelsProtocol)
        assert result.labels
