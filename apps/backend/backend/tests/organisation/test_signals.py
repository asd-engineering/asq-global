"""
backend.tests.organisation.test_signals
"""

import pytest

from backend.apps.account_organisation.models import (
    AccountOrganisationRoleModel,
)
from backend.apps.account_organisation.stores.protocols import (
    AccountOrganisationRoleProtocol,
)
from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.apps.organisation.models import OrganisationModel
from backend.apps.organisation.signals.updated import Updated_
from backend.apps.organisation.types import OrganisationTypes
from backend.apps.organisation.signals.created import Created
from backend.apps.organisation.signals.read import Read_
from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.apps.organisation_reliability_rating.models import (
    OrganisationRatingModel,
)
from backend.apps.organisation_reliability_rating.stores.protocols import (
    OrganisationRatingProtocol,
)
from backend.utils.requests_mocks import MOCKED_ZAPIER_RESPONSE


@pytest.mark.asyncio
class TestSignals:
    _record = {
        'organisation_id': 1,
        'organisation_type': OrganisationTypes.PUBLIC.value,
        'organisation_name': 'Org name',
        'coc': 75224421,
        'coc_geo_id': 1,
        'address': 'Address',
        'vat_number': 'NL858786692B01',
        'vat_rate': 21,
        'is_finance_coc_geo': False,
        'finance_geo_id': 1,
        'finance_address': 'Address',
        'finance_email': 'finance_email@email.com',
        'service_fee': 15,
        'account_id': 1,
        'slug': 'slfjgskgsljgl',
        'has_public_page': True,
    }

    def _get_organisation_protocol(self):
        return OrganisationProtocol(
            organisation=OrganisationModel(**self._record)
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (Read_, '_get_organisation_protocol', OutroProtocol),
            (Created, '_get_organisation_protocol', OutroProtocol),
            (Updated_, '_get_organisation_protocol', OutroProtocol),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        if signal_class == Created:
            signal_.input(
                AccountOrganisationRoleProtocol(
                    account_organisation_role=AccountOrganisationRoleModel.model_validate(
                        {
                            'account_id': 1,
                            'organisation_id': 1,
                            'role_id': 1,
                        }
                    )
                )
            )
            assert not signal_.is_active()

            signal_.input(
                OrganisationRatingProtocol(
                    rating=OrganisationRatingModel.model_validate(
                        {
                            'organisation_id': 1,
                            'score': 10,
                        }
                    )
                )
            )
            assert not signal_.is_active()

            signal_.input(
                AnalyticsWebhookProtocol(analytics_data=MOCKED_ZAPIER_RESPONSE)
            )
            assert not signal_.is_active()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert hasattr(result, 'is_ready')
        assert result.is_ready
