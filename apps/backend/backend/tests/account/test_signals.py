"""
backend.tests.account.test_signals
"""

import uuid

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.account.signals.access_token_refreshed import (
    AccessTokenRefreshed,
)
from backend.apps.account.signals.access_token_retrieved import (
    AccessTokenRetrieved_,
    AccessTokenRetrieved,
)
from backend.apps.account.signals.account_updated import AccountUpdated
from backend.apps.account.signals.auth_token_deleted import AuthTokenDeleted
from backend.apps.account.signals.auth_token_retrieved import (
    AuthTokenRetrieved,
)
from backend.apps.account.signals.deleted import Deleted, DeletedAccountSignal
from backend.apps.account.signals.email_verified import EmailVerified
from backend.apps.account.signals.listed import Listed
from backend.apps.account.signals.phone_verified import PhoneVerified
from backend.apps.account.signals.read import Read_
from backend.apps.account.signals.registered import Registered
from backend.apps.account.signals.social_auth_token_retrieved import (
    SocialAuthTokenRetrieved,
)
from backend.apps.account.signals.switched import Switched
from backend.apps.account.signals.verification_resent import VerificationResent
from backend.apps.account.stores.protocols import (
    AccountProtocol,
    AccountsProtocol,
    AuthTokenProtocol,
    RefreshedAccessTokenProtocol,
    UserDataDeletionProtocol,
    ResentVerificationProtocol,
)
from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.base.protocols import OutroProtocol, GraphOutroProtocol
from backend.apps.chat.stores.protocols import CreatedChatTokensProtocol
from backend.apps.rel_account_event.stores.protocols import UserEventsProtocol
from backend.utils.requests_mocks import MOCKED_ZAPIER_RESPONSE


@pytest.mark.asyncio
class TestSignals:
    _account = {
        'account_id': 2,
        'email': 'rxwmjop@example.com',
        'first_name': 'VTw6BOUjHixxGgmzQNf',
        'last_name': '43ytkszfsjghsjfh',
        'phone': None,
        'is_subscribed': True,
        'locale': 'EN',
        'social_networks': {},
        'email_verified': True,
        'phone_verified': False,
        'is_pending_update': False,
        'role_type': None,
        'organisation_id': None,
        'account_state': 'VENDOR',
        'chat_user_id': uuid.uuid4().hex,
    }

    def _get_verified_phone_protocol(self):
        account = self._account.copy()
        account['phone_verified'] = True
        account['access_token'] = '94726796983769879867toegl'
        account['refresh_token'] = '94726796983769879867toegl'
        return AccountProtocol(account=AccountModel(**account))

    def _get_verified_email_protocol(self):
        account = self._account.copy()
        account['access_token'] = '94726796983769879867toegl'
        account['refresh_token'] = '94726796983769879867toegl'
        return AccountProtocol(account=AccountModel(**account))

    def _get_account_protocol(self):
        return AccountProtocol(account=AccountModel(**self._account))

    @staticmethod
    def _get_empty_account_protocol():
        return AccountProtocol(account=None)

    def _get_accounts_protocol(self):
        return AccountsProtocol(accounts=[AccountModel(**self._account)])

    def _get_created_account_protocol(self):
        account = self._account.copy()
        token = uuid.uuid4().hex
        account['access_token'] = token
        account['refresh_token'] = token
        return AccountProtocol(account=AccountModel(**account))

    def _get_social_auth_token_protocol(self):
        account = self._account.copy()
        token = uuid.uuid4().hex
        account['access_token'] = token
        account['refresh_token'] = token
        return AccountProtocol(account=AccountModel(**account))

    @staticmethod
    def _get_auth_token_protocol():
        data = {
            'token': 'token',
            'code': 'code',
            'login': 'login@aa.com',
            'is_email': True,
            'account_id': 1,
        }
        return AuthTokenProtocol(data_for_auth=data)

    @staticmethod
    def _get_refresh_token_protocol():
        return RefreshedAccessTokenProtocol(
            is_access_token_refreshed=True,
            access_token='aaaa',
            refresh_token='fsdfsd',
        )

    @staticmethod
    def _get_user_data_deletion_protocol():
        return UserDataDeletionProtocol(
            url='https://dev.asq.global',
            confirmation_code='fsdfsd',
        )

    @staticmethod
    def _get_resent_verification_protocol():
        return ResentVerificationProtocol(is_verification_resent=True)

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (PhoneVerified, '_get_verified_phone_protocol', OutroProtocol),
            (EmailVerified, '_get_verified_email_protocol', OutroProtocol),
            (AccountUpdated, '_get_account_protocol', OutroProtocol),
            (
                Read_,
                '_get_account_protocol',
                OutroProtocol,
            ),
            (Registered, '_get_created_account_protocol', OutroProtocol),
            (
                SocialAuthTokenRetrieved,
                '_get_social_auth_token_protocol',
                OutroProtocol,
            ),
            (AuthTokenRetrieved, '_get_auth_token_protocol', OutroProtocol),
            (
                AccessTokenRefreshed,
                '_get_refresh_token_protocol',
                OutroProtocol,
            ),
            (Switched, '_get_account_protocol', GraphOutroProtocol),
            (Listed, '_get_accounts_protocol', GraphOutroProtocol),
            (AccessTokenRetrieved_, '_get_account_protocol', OutroProtocol),
            (
                AccessTokenRetrieved,
                '_get_account_protocol',
                GraphOutroProtocol,
            ),
            (
                AccessTokenRetrieved,
                '_get_empty_account_protocol',
                GraphOutroProtocol,
            ),
            (Deleted, '_get_user_data_deletion_protocol', OutroProtocol),
            (
                AuthTokenDeleted,
                '_get_account_protocol',
                OutroProtocol,
            ),
            (
                VerificationResent,
                '_get_resent_verification_protocol',
                OutroProtocol,
            ),
            (
                DeletedAccountSignal,
                '_get_account_protocol',
                GraphOutroProtocol,
            ),
        ],
    )
    async def test_signals(
        self,
        signal_class,
        protocol_func,
        expected_output_protocol,
    ):
        signal = signal_class()

        if signal_class in [Registered, SocialAuthTokenRetrieved]:
            signal.input(CreatedChatTokensProtocol(are_tokens_created=True))
            assert not signal.is_active()

            signal.input(UserEventsProtocol(events=[]))
            assert not signal.is_active()

            signal.input(
                AnalyticsWebhookProtocol(analytics_data=MOCKED_ZAPIER_RESPONSE)
            )
            assert not signal.is_active()

        signal.input(getattr(self, protocol_func)())
        assert signal.is_active()

        result = await signal.output()
        assert isinstance(result, expected_output_protocol)
        assert result.is_ready
