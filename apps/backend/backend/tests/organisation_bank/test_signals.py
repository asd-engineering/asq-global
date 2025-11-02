"""
backend.tests.organisation_bank.test_signals
"""

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.organisation_bank.models import OrganisationBank
from backend.apps.organisation_bank.signals.checked_bank_data import (
    CheckedBankData,
)
from backend.apps.organisation_bank.stores.protocols import (
    SpecificOrganisationBankDataProtocol,
)
from backend.tests.organisation_bank import IBAN, BANK_ASCRIPTION


@pytest.mark.asyncio
class TestSignals:
    _specific_organisation_bank_info = {
        'organisation_bank_id': 1,
        'organisation_id': 1,
        'bank_ascription': BANK_ASCRIPTION,
        'iban': IBAN,
        'is_active': None,
        'account_type': None,
        'is_joined_account': None,
        'country_name': None,
    }

    def _get_specific_organisation_bank_info_protocol(self):
        organisation_bank = OrganisationBank.model_validate(
            self._specific_organisation_bank_info
        )
        return SpecificOrganisationBankDataProtocol(
            organisation_bank_info=organisation_bank
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (
                CheckedBankData,
                '_get_specific_organisation_bank_info_protocol',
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
