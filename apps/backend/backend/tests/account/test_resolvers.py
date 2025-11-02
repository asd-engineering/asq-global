"""
backend.tests.account.test_resolvers
"""

import pytest

from backend.apps.account.social_network_clients import NETWORK_CLIENTS
from backend.apps.account.types import AuthFlow
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.account.test_stores_1 import MOCKED_AUTHORIZE_URL


@pytest.mark.asyncio
class TestGetSocialNetworkAuthorizationUrlResolver(GQLReadingMixin):
    GQL_FILE_PATH = (
        'tests/account/queries/get_social_network_authorization_url.gql'
    )

    async def test_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        monkeypatch,
    ):
        # set request account
        req = ttftt_engine_context['req']
        ttftt_engine_context['req'] = req

        auth_flow = AuthFlow.LOGIN.value
        network_name = 'google'

        client = NETWORK_CLIENTS.get(network_name, {}).get('client')
        monkeypatch.setattr(
            client,
            'get_authorize_url',
            lambda *args, **kwargs: MOCKED_AUTHORIZE_URL,
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={'auth_flow': auth_flow, 'social_network': network_name},
            context=ttftt_engine_context,
        )
        assert (
            result['data']['get_social_network_authorization_url']['auth_flow']
            == auth_flow
        )
        assert (
            result['data']['get_social_network_authorization_url'][
                'authorization_url'
            ]
            == MOCKED_AUTHORIZE_URL
        )
