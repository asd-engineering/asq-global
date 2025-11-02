"""
backend.tests.organisation_reliability_rating.test_signals
"""

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.organisation_reliability_rating.models import (
    OrganisationRatingModel,
)
from backend.apps.organisation_reliability_rating.signals.read import Read
from backend.apps.organisation_reliability_rating.stores.protocols import (
    OrganisationRatingProtocol,
)


@pytest.mark.asyncio
class TestSignals:
    @staticmethod
    def _get_organisation_rating_protocol():
        return OrganisationRatingProtocol(
            rating=OrganisationRatingModel.model_validate(
                {
                    'organisation_id': 1,
                    'score': 10,
                }
            )
        )

    @staticmethod
    def _get_empty_organisation_rating_protocol():
        return OrganisationRatingProtocol(rating=None)

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (Read, '_get_organisation_rating_protocol', GraphOutroProtocol),
            (
                Read,
                '_get_empty_organisation_rating_protocol',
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
