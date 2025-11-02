"""
backend.tests.test_signals
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import (
    AccountProtocol,
)
from backend.apps.admin.models import BookingPayoutModel
from backend.apps.admin.signals.access_token_retrieved import (
    AccessTokenRetrieved,
)
from backend.apps.admin.signals.all_booking_payouts_listed import (
    AllBookingPayoutsListed,
)
from backend.apps.admin.stores.protocols import BookingPayoutsProtocol
from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.invoice.types import PayoutStatus


@pytest.mark.asyncio
class TestSignals:
    _account = {
        'account_id': 15,
        'email': 'test@asq.global',
        'first_name': 'rr9jdOmesyD',
        'last_name': 'J33zDoDYzPv2Y5',
        'phone': None,
        'is_subscribed': False,
        'locale': 'NL',
        'social_networks': None,
        'email_verified': True,
        'phone_verified': True,
        'is_pending_update': True,
        'role_type': None,
        'organisation_id': None,
        'access_token': 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9',
        'refresh_token': '1wFQKD814C22LXkL3l5a-uANrg6zOBlQwEhDYomiKZA',
    }

    def _get_account_protocol(self):
        return AccountProtocol(account=AccountModel(**self._account))

    @staticmethod
    def _get_bookings_protocol():
        model = {
            'booking_id': 1,
            'venue_name': 'Venue name',
            'space_name': 'Space name',
            'iban_name': 'Organisation name',
            'amount_paid': 100.00,
            'payout_amount': 90.0,
            'iban_number': 'NL00TEST0000000000',
            'invoice_number': '0000000000',
            'invoice_date': '01-01-1970',
            'payout_status': PayoutStatus.PENDING.value,
            'payout_id': 1,
            'payout_date': '01-01-1970 00:00',
        }
        booking = BookingPayoutModel(**model)
        return BookingPayoutsProtocol(bookings=[booking])

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (
                AccessTokenRetrieved,
                '_get_account_protocol',
                GraphOutroProtocol,
            ),
            (
                AllBookingPayoutsListed,
                '_get_bookings_protocol',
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
