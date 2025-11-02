"""
backend.tests.account.test_stores_1
"""

import enum
import json
import socket
import time
from asyncio import sleep
from typing_extensions import Literal

import jwt
import pytest
from aiohttp.test_utils import make_mocked_request
from mock import Mock, PropertyMock

from backend.apps.account.extractors.protocols import (
    ExtractedRefreshTokenProtocol,
    ExtractedAccessTokenProtocol,
    ExtractedWebsocketsProtocol,
    ExtractedLoginProtocol,
    ExtractedQueryAccessTokenProtocol,
    ExtractedSocialNetworkProtocol,
    ExtractedSocialRegistrationPayloadProtocol,
    ExtractedEmailTokenProtocol,
    ExtractedFacebookSignedRequestProtocol,
)
from backend.apps.account.models import AccountModel
from backend.apps.account.social_network_clients import NETWORK_CLIENTS
from backend.apps.account.stores.access_token import (
    AccessToken,
    AccessTokenByEmailToken,
)
from backend.apps.account.stores.account_last_seen import AccountLastSeen
from backend.apps.account.stores.auth_token import AuthToken
from backend.apps.account.stores.deleted_account import DeletedAccount
from backend.apps.account.stores.deleted_auth_token import DeletedAuthToken
from backend.apps.account.stores.refreshed_access_token import (
    RefreshedAccessToken,
)
from backend.apps.account.stores.restored_user_role import RestoredUserRole
from backend.apps.account.stores.social_auth_token import SocialAuthToken
from backend.apps.account.stores.social_authorization_url import (
    SocialAuthorizationUrl,
)
from backend.apps.account.stores.specific_account import (
    SpecificVendorAccountByBookingId,
    SpecificBookerAccountByBookingId,
)
from backend.apps.account.stores.user_data_deletion import UserDataDeletion
from backend.apps.account.stores.protocols import (
    AccountProtocol,
    RefreshedAccessTokenProtocol,
    DeletedAuthTokenProtocol,
    UserDataDeletionProtocol,
)
from backend.apps.account.types import (
    UserRoleStates,
    AuthFlow,
    SocialNetworkType,
)
from backend.apps.account.validators.models import (
    SocialNetworkRegistrationInputModel,
)
from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.main import settings
from backend.tests.account.test_extractors import TEST_SIGNED_REQUEST
from backend.tests.conftest import not_raises
from backend.utils.exceptions import (
    JsonBadRequest,
    ApiPermissionError,
)


ACCOUNT_REGISTRATION_FIELDS = {
    'email': '1234@asq.global',
    'first_name': 'tester',
    'last_name': 'test',
    'phone': {'formatted_number': '+31638060874', 'region_code': 'NL'},
    'is_subscribed': False,
}


class SocialAuthTokenCases(enum.Enum):
    NEW_USER_LOCALE_EN = enum.auto()
    NEW_USER_LOCALE_NL = enum.auto()
    NEW_USER_LOCALE_FR = enum.auto()
    NEW_USER_LOCALE_NONE = enum.auto()
    NEW_USER_LAST_NAME_NONE = enum.auto()
    LOCALE_FROM_REQUEST = enum.auto()
    EXISTING_USER_VENDOR = enum.auto()
    EXISTING_USER_BOOKER = enum.auto()
    SOCIAL_EMAIL_IS_CAPITALIZED = enum.auto()
    SOCIAL_EMAIL_IS_IN_UPPERCASE = enum.auto()
    SOCIAL_NETWORK_IS_FACEBOOK = enum.auto()
    AUTH_FLOW_NAME_IS_SIGNUP = enum.auto()


MOCKED_OAUTH_CLIENT_ACCESS_TOKEN = 'any_access_token_here'


@pytest.mark.asyncio
class TestSocialAuthToken:
    @staticmethod
    async def _get_user_email(conn, test_case):
        if test_case in (
            SocialAuthTokenCases.NEW_USER_LOCALE_EN,
            SocialAuthTokenCases.NEW_USER_LOCALE_NL,
            SocialAuthTokenCases.NEW_USER_LOCALE_FR,
            SocialAuthTokenCases.NEW_USER_LOCALE_NONE,
            SocialAuthTokenCases.LOCALE_FROM_REQUEST,
            SocialAuthTokenCases.SOCIAL_NETWORK_IS_FACEBOOK,
        ):
            return 'john.doe@gmail.com'
        elif test_case == SocialAuthTokenCases.SOCIAL_EMAIL_IS_CAPITALIZED:
            return 'John.doe@gmail.com'
        elif test_case == SocialAuthTokenCases.SOCIAL_EMAIL_IS_IN_UPPERCASE:
            return 'JOHN.DOE@gmail.com'

        user_email = await conn.fetchval(
            """
            select email from account where locale = 'NL' and account_state = 'BOOKER' order by random() limit 1;
            """
        )
        await conn.execute(
            """
            update  account a
            set     ts_updated = now()
            where   a.email = $1;
            """,
            user_email,
        )
        assert user_email
        return user_email

    @pytest.mark.parametrize(  # noqa: C901
        'test_case,expected_error',
        [
            (SocialAuthTokenCases.EXISTING_USER_VENDOR, not_raises(Exception)),
            (SocialAuthTokenCases.EXISTING_USER_BOOKER, not_raises(Exception)),
            # New user is logging in - account must be created, first and last name fetched from the social network
            (SocialAuthTokenCases.NEW_USER_LOCALE_EN, not_raises(Exception)),
            (SocialAuthTokenCases.NEW_USER_LOCALE_NL, not_raises(Exception)),
            # User with French locale - must be rolled back to default NL
            (SocialAuthTokenCases.NEW_USER_LOCALE_FR, not_raises(Exception)),
            (SocialAuthTokenCases.NEW_USER_LOCALE_NONE, not_raises(Exception)),
            (
                SocialAuthTokenCases.NEW_USER_LAST_NAME_NONE,
                not_raises(Exception),
            ),
            (SocialAuthTokenCases.LOCALE_FROM_REQUEST, not_raises(Exception)),
            (
                SocialAuthTokenCases.SOCIAL_EMAIL_IS_CAPITALIZED,
                not_raises(Exception),
            ),
            (
                SocialAuthTokenCases.SOCIAL_EMAIL_IS_IN_UPPERCASE,
                not_raises(Exception),
            ),
            (
                SocialAuthTokenCases.SOCIAL_NETWORK_IS_FACEBOOK,
                not_raises(Exception),
            ),
            (
                SocialAuthTokenCases.AUTH_FLOW_NAME_IS_SIGNUP,
                not_raises(Exception),
            ),
        ],
    )
    async def test_social_auth_token(  # noqa: C901
        self,
        db_protocol_rollback,  # conftest_fixture
        test_case,
        monkeypatch,  # pytest fixture
        mocked_aiohttp_request,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        expected_state = UserRoleStates.BOOKER.value
        account_state = None

        if test_case == SocialAuthTokenCases.EXISTING_USER_VENDOR:
            expected_state = account_state = UserRoleStates.VENDOR.value

        if test_case == SocialAuthTokenCases.EXISTING_USER_BOOKER:
            expected_state = account_state = UserRoleStates.BOOKER.value

        store = SocialAuthToken(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        user_email = await self._get_user_email(conn, test_case)

        social_locale = 'nl'
        expected_locale = 'nl'
        if test_case == SocialAuthTokenCases.NEW_USER_LOCALE_EN:
            social_locale = 'en'
            expected_locale = 'en'
        elif test_case == SocialAuthTokenCases.NEW_USER_LOCALE_FR:
            social_locale = 'fr'
        elif test_case == SocialAuthTokenCases.NEW_USER_LOCALE_NONE:
            social_locale = None
        if test_case == SocialAuthTokenCases.LOCALE_FROM_REQUEST:
            social_locale = 'nl'
            expected_locale = 'en'

        network_name = SocialNetworkType.GOOGLE.value

        if test_case == SocialAuthTokenCases.SOCIAL_NETWORK_IS_FACEBOOK:
            network_name = SocialNetworkType.FACEBOOK.value
        client = NETWORK_CLIENTS.get(network_name, {}).get('client')

        class OauthUser:
            id = 'someId'
            first_name = 'John'
            last_name = (
                'Doe'
                if test_case != SocialAuthTokenCases.NEW_USER_LAST_NAME_NONE
                else None
            )
            email = user_email
            locale = social_locale
            picture = 'https://media.asq.global/examples/feedback/female/image-lorem-face-3777__l1EaRAek9.jpg'

        oauth_user = OauthUser()

        async def _get_mocked_oauth_response(*args, **kwargs):
            return oauth_user, None

        async def _get_mocked_access_token(*args, **kwargs):
            return MOCKED_OAUTH_CLIENT_ACCESS_TOKEN, {}

        monkeypatch.setattr(client, 'user_info', _get_mocked_oauth_response)
        monkeypatch.setattr(
            client, 'get_access_token', _get_mocked_access_token
        )

        auth_flow_name = AuthFlow.LOGIN.value
        if test_case == SocialAuthTokenCases.AUTH_FLOW_NAME_IS_SIGNUP:
            auth_flow_name = AuthFlow.SIGNUP.value

        extracted_social_network_protocol = ExtractedSocialNetworkProtocol(
            network=network_name, auth_flow=auth_flow_name
        )
        store.input(extracted_social_network_protocol)
        assert not store.is_active()

        extracted_social_registration_payload_protocol = ExtractedSocialRegistrationPayloadProtocol(
            registration_payload=SocialNetworkRegistrationInputModel.model_validate(
                {
                    'token': 'fake_token',
                    'account_state': account_state,
                    'locale': 'EN'
                    if test_case == SocialAuthTokenCases.LOCALE_FROM_REQUEST
                    else None,
                    'auth_flow': auth_flow_name,
                }
            )
        )
        store.input(extracted_social_registration_payload_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, AccountProtocol)
            assert result.account

            # check the Oauth access token was successfully obtained and set to the client
            assert client.access_token == MOCKED_OAUTH_CLIENT_ACCESS_TOKEN

            # check the email is always in lowercase
            assert result.account.email == user_email.lower()

            # Check the account state is set correctly
            assert result.account.account_state == expected_state

            # Check the social id and network is set correctly
            assert (
                result.account.social_networks[network_name] == oauth_user.id
            )

            # Check the account data is fetched from the social network for the first login
            # and not fetched if user was registered before the login
            has_account_data_changed = test_case in (
                SocialAuthTokenCases.NEW_USER_LOCALE_EN,
                SocialAuthTokenCases.NEW_USER_LOCALE_NL,
                SocialAuthTokenCases.NEW_USER_LOCALE_FR,
                SocialAuthTokenCases.NEW_USER_LOCALE_NONE,
                SocialAuthTokenCases.LOCALE_FROM_REQUEST,
                SocialAuthTokenCases.SOCIAL_EMAIL_IS_CAPITALIZED,
                SocialAuthTokenCases.SOCIAL_EMAIL_IS_IN_UPPERCASE,
                SocialAuthTokenCases.SOCIAL_NETWORK_IS_FACEBOOK,
            )

            assert (
                result.account.first_name == oauth_user.first_name
            ) is has_account_data_changed
            assert (
                result.account.last_name
                == (
                    oauth_user.last_name
                    if test_case
                    != SocialAuthTokenCases.NEW_USER_LAST_NAME_NONE
                    else 'ASQ Global'
                )
            ) is has_account_data_changed

            # check the welcome email is sent only on signup
            assert (
                await conn.fetchval(
                    """
                        select  case when a.ts_updated is null then true
                                else false end is_created
                        from    account a
                        where   a.email = $1;
                    """,
                    user_email,
                )
                is False
                if test_case
                not in (
                    SocialAuthTokenCases.NEW_USER_LOCALE_EN,
                    SocialAuthTokenCases.NEW_USER_LOCALE_NL,
                    SocialAuthTokenCases.NEW_USER_LOCALE_FR,
                    SocialAuthTokenCases.NEW_USER_LOCALE_NONE,
                    SocialAuthTokenCases.LOCALE_FROM_REQUEST,
                    SocialAuthTokenCases.SOCIAL_EMAIL_IS_CAPITALIZED,
                    SocialAuthTokenCases.SOCIAL_EMAIL_IS_IN_UPPERCASE,
                    SocialAuthTokenCases.SOCIAL_NETWORK_IS_FACEBOOK,
                )
                else True
            )

            # check the user locale is fetched from the browser with default rollback to NL
            assert result.account.locale == expected_locale.upper()

            if test_case in (
                SocialAuthTokenCases.NEW_USER_LOCALE_EN,
                SocialAuthTokenCases.NEW_USER_LOCALE_NL,
                SocialAuthTokenCases.NEW_USER_LOCALE_FR,
                SocialAuthTokenCases.NEW_USER_LOCALE_NONE,
                SocialAuthTokenCases.LOCALE_FROM_REQUEST,
                SocialAuthTokenCases.SOCIAL_NETWORK_IS_FACEBOOK,
            ):
                # check signup source is set correctly
                assert (
                    await conn.fetchval(
                        """
                    select signup_source from account where account_id = $1;
                    """,
                        result.account.account_id,
                    )
                    == network_name
                )

            # check account permissions
            assert (
                await conn.fetchval(
                    """
                select  (event_permissions ->> 'ALLOWED_TO_CANCEL_PAID_BOOKINGS_AS_VENDOR')::boolean
                from    account
                where   account_id = $1;
                """,
                    result.account.account_id,
                )
                == (
                    test_case
                    in (
                        SocialAuthTokenCases.EXISTING_USER_VENDOR,
                        SocialAuthTokenCases.EXISTING_USER_BOOKER,
                        SocialAuthTokenCases.AUTH_FLOW_NAME_IS_SIGNUP,
                        SocialAuthTokenCases.NEW_USER_LAST_NAME_NONE,
                    )
                )
            )

            # check user avatar was set
            assert await conn.fetchval(
                """
                    select 1 from image where entity_type = 'ACCOUNT' and entity_id = $1;
                    """,
                result.account.account_id,
            )


@pytest.mark.asyncio
class TestAccessToken:
    @staticmethod
    async def _get_auth_token_details(
        db_protocol_rollback,
        test_case,
        account_protocol,
        mocked_aiohttp_request,
    ):
        result = {}

        if test_case in ('all_ok',):
            login_method = account_protocol.account.email

            store = AuthToken(request=mocked_aiohttp_request)
            extracted_login_protocol = ExtractedLoginProtocol(
                login=login_method
            )
            store.input(extracted_login_protocol)
            store.input(db_protocol_rollback)
            store_result = await store.output()
            result = store_result.data_for_auth
        return result

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('all_ok', not_raises(Exception)),
            ('cache_is_empty_with_email', pytest.raises(ApiPermissionError)),
            ('cache_is_empty_with_phone', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_access_token(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
        expected_error,
    ):
        store = AccessToken(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        auth_token_details = await self._get_auth_token_details(
            db_protocol_rollback,
            test_case,
            account_protocol,
            mocked_aiohttp_request,
        )
        token = auth_token_details.get(
            'token',
            '123456'
            if test_case == 'cache_is_empty_with_phone'
            else 'invalid_token',
        )
        account_id = auth_token_details.get('account_id', 1)

        extracted_query_access_token_protocol = (
            ExtractedQueryAccessTokenProtocol(token=token)
        )
        store.input(extracted_query_access_token_protocol)
        assert not store.is_active()

        mock_socket = Mock(spec=socket.socket)
        mock_socket.closed = PropertyMock(return_value=False)

        extracted_websockets = ExtractedWebsocketsProtocol(
            websockets={str(account_id): {mock_socket}}
        )
        store.input(extracted_websockets)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, AccountProtocol)
            assert result.account.access_token


TEST_EMAIL_TOKEN = 'asdfghjkl'


@pytest.mark.asyncio
class TestAccessTokenByEmailToken:
    @staticmethod
    def _get_extracted_email_token_protocol(test_case):
        email_token = (
            TEST_EMAIL_TOKEN if test_case != 'has_no_email_token' else 'None'
        )

        if test_case == 'has_no_cache_details':
            email_token = email_token.replace('a', 'z')
        return ExtractedEmailTokenProtocol(email_token=email_token)

    @pytest.mark.parametrize(
        'test_case',
        [
            'happy_path',
            'has_no_email_token',
            'has_no_cache_details',
            'has_no_such_account',
        ],
    )
    async def test_access_token_by_email_token(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        test_case,
    ):
        cache = mocked_aiohttp_request.app['redis']
        conn = db_protocol_rollback.connection
        account_id = (
            await conn.fetchval(
                """
            select account_id from account order by random() limit 1;
            """
            )
            if test_case != 'has_no_such_account'
            else 999999
        )
        assert account_id

        await cache.set(
            f'email_token:{TEST_EMAIL_TOKEN}',
            json.dumps({'account_id': account_id}),
        )

        store = AccessTokenByEmailToken(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_email_token_protocol = (
            self._get_extracted_email_token_protocol(test_case)
        )
        store.input(extracted_email_token_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, AccountProtocol)

        if test_case == 'happy_path':
            assert result.account.access_token
            assert result.account.refresh_token
            assert result.account.account_id == account_id
        else:
            assert not result.account


@pytest.mark.asyncio
class TestRefreshedAccessToken:
    @pytest.mark.parametrize(
        'refresh_token_valid,expected_error',
        [
            (True, not_raises(Exception)),
            (False, pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_refresh_access_token(
        self,
        refresh_token_valid,
        expected_error,
        mocked_aiohttp_request,
    ):
        cache = mocked_aiohttp_request.app['redis']

        store = RefreshedAccessToken(request=mocked_aiohttp_request)

        payload = {'id': 1, 'email': 'test@asq.global', 'timest': time.time()}

        access_token = jwt.encode(payload, settings.ACCESS_TOKEN_KEY)
        key = f'access_token:{access_token}'
        await cache.set(key, access_token)

        payload['access_token'] = access_token
        refresh_token = jwt.encode(payload, settings.REFRESH_TOKEN_KEY)

        if refresh_token_valid:
            key = f'refresh_token:{refresh_token}'
            await cache.set(key, refresh_token)

        extracted_refresh_token = ExtractedRefreshTokenProtocol(
            token=str(refresh_token)
        )
        store.input(extracted_refresh_token)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, RefreshedAccessTokenProtocol)
            assert result.is_access_token_refreshed
            new_access_token = result.access_token
            new_refresh_token = result.refresh_token

            # check the old access and refresh tokens are removed from the cache
            assert not await cache.get(f'access_token:{access_token}')
            assert not await cache.get(f'refresh_token:{refresh_token}')

            # check new tokens are saved to cache
            await sleep(1)  # let the spawn job be finished
            assert await cache.get(f'access_token:{new_access_token}')
            assert await cache.get(f'refresh_token:{new_refresh_token}')


@pytest.mark.asyncio
class TestDeletedAuthToken:
    async def test_deleted_auth_token(self, mocked_aiohttp_request):
        cache = mocked_aiohttp_request.app['redis']

        store = DeletedAuthToken(request=mocked_aiohttp_request)

        payload = {'id': 1, 'email': 'test@asq.global', 'timest': time.time()}
        access_token = jwt.encode(payload, settings.ACCESS_TOKEN_KEY)
        key = f'access_token:{access_token}'
        await cache.set(key, access_token)

        payload['access_token'] = access_token
        refresh_token = jwt.encode(payload, settings.REFRESH_TOKEN_KEY)
        key = f'refresh_token:{refresh_token}'
        await cache.set(key, refresh_token)

        extracted_token = ExtractedAccessTokenProtocol(
            access_token=str(access_token)
        )
        store.input(extracted_token)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, DeletedAuthTokenProtocol)
        assert result.is_auth_token_deleted

        # check the access and refresh tokens are removed from cache
        assert not await cache.get(f'access_token:{access_token}')
        assert not await cache.get(f'refresh_token:{refresh_token}')


@pytest.mark.asyncio
class TestAccountLastSeen:
    @pytest.mark.parametrize(
        'has_account',
        [True, False],
    )
    async def test_account_last_seen(
        self,
        db_protocol_rollback,  # conftest fixture
        get_vendor,  # conftest fixture
        has_account,
    ):
        conn = db_protocol_rollback.connection

        store = AccountLastSeen()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        account_protocol = AccountProtocol(
            account=get_vendor if has_account else None
        )
        store.input(account_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, AccountProtocol)

        assert bool(result.account) == has_account
        if has_account:
            # check the `ts_last_seen` column was successfully updated
            assert await conn.fetchval(
                """
                select ts_last_seen from account where account_id = $1;
                """,
                account_protocol.account.account_id,
            )


MOCKED_AUTHORIZE_URL = (
    'https://accounts.google.com/o/oauth2/v2/auth/oauthchooseaccount?'
    'redirect_uri=http%3A%2F%2Flocalhost%3A3000%3FauthPopup%3Dlogin&'
    'scope=email%20profile&client_id=327230591722-saald7ctdvm7cv4bctubb7te6v62n9po.apps.googleusercontent.com&'
    'response_type=code&flowName=GeneralOAuthFlow'
)


@pytest.mark.asyncio
class TestSocialAuthorizationUrl:
    @pytest.mark.parametrize(
        'test_case',
        [
            'happy_path',
            'facebook',
            'signup',
        ],
    )
    async def test_social_authorization_url(
        self,
        test_case: Literal['facebook', 'google'],
        monkeypatch,  # pytest fixture
    ):
        store = SocialAuthorizationUrl()

        network: Literal['facebook', 'google'] = (
            test_case if test_case == 'facebook' else 'google'
        )
        auth_flow_name = (
            AuthFlow.SIGNUP if test_case == 'signup' else AuthFlow.LOGIN
        )
        extracted_social_network_protocol = ExtractedSocialNetworkProtocol(
            auth_flow=auth_flow_name,
            network=network,
        )
        store.input(extracted_social_network_protocol)
        assert store.is_active()

        client = NETWORK_CLIENTS.get(network, {}).get('client')
        monkeypatch.setattr(
            client,
            'get_authorize_url',
            lambda *args, **kwargs: MOCKED_AUTHORIZE_URL,
        )

        result = await store.output()
        assert isinstance(result, GraphOutroProtocol)
        assert result.response.get('authorization_url') == MOCKED_AUTHORIZE_URL


TEST_FACEBOOK_APPLICATION_SECRET_KEY = '214e4cb484c28c35f18a70a3d735999b'


@pytest.mark.asyncio
class TestUserDataDeletion:
    @staticmethod
    def _get_extracted_facebook_signed_request_protocol(test_case):
        signed_request = TEST_SIGNED_REQUEST

        if test_case == 'invalid_signature_corrupted_payload':
            signed_request = TEST_SIGNED_REQUEST[:-1]
        return ExtractedFacebookSignedRequestProtocol(
            signed_request=signed_request
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('facebook_post_request_is_valid', not_raises(Exception)),
            (
                'invalid_signature_facebook_app_secret_mismatch',
                pytest.raises(JsonBadRequest),
            ),
            (
                'invalid_signature_corrupted_payload',
                pytest.raises(JsonBadRequest),
            ),
        ],
    )
    async def test_user_data_deletion(self, test_case, expected_error):
        store = UserDataDeletion()

        if test_case != 'invalid_signature_facebook_app_secret_mismatch':
            settings.FACEBOOK_APP_SECRET = TEST_FACEBOOK_APPLICATION_SECRET_KEY
        else:
            settings.FACEBOOK_APP_SECRET = '7592ed723cc2f034889a4f3cb5ef0261'

        extracted_facebook_signed_request_protocol = (
            self._get_extracted_facebook_signed_request_protocol(test_case)
        )
        store.input(extracted_facebook_signed_request_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, UserDataDeletionProtocol)
            assert result.url
            assert result.confirmation_code

            assert result.confirmation_code == result.url.split('/')[4]


@pytest.mark.asyncio
class TestRestoredUserRole:
    @staticmethod
    async def _get_deleted_auth_token_protocol(test_case, conn):
        vendor_account_id = await conn.fetchval(
            """
            select  a.account_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            where   a.account_state = 'VENDOR'::accountstates
            order by random()
            limit   1;
            """
        )
        assert vendor_account_id

        account_id = vendor_account_id

        if test_case in (
            'user_is_vendor_logs_out_as_booker',
            'user_is_booker_logs_out_as_vendor_with_no_organisation_created',
            'user_is_booker_logs_out_as_vendor_with_organisation_created',
            'user_is_booker_logs_out_as_booker',
            'user_is_team_member_logs_out_as_booker',
        ):
            await conn.execute(
                """
                update account set account_state = 'BOOKER'::accountstates where account_id = $1;
                """,
                account_id,
            )

        if test_case in (
            'user_is_booker_logs_out_as_vendor_with_no_organisation_created',
            'user_is_booker_logs_out_as_booker',
        ):
            await conn.execute(
                """
                delete from account_organisation_role where account_id = $1;
                """,
                account_id,
            )

        if test_case in (
            'user_is_team_member_logs_out_as_team_member',
            'user_is_team_member_logs_out_as_booker',
        ):
            await conn.execute(
                """
                update account_organisation_role set role_id = 2 where account_id = $1;
                """,
                account_id,
            )

        return DeletedAuthTokenProtocol(
            account_id=account_id,
            is_auth_token_deleted=True,
        )

    @pytest.mark.parametrize(
        'test_case,expected_restored_role',
        [
            ('user_is_vendor_logs_out_as_vendor', UserRoleStates.VENDOR.value),
            ('user_is_vendor_logs_out_as_booker', UserRoleStates.VENDOR.value),
            (
                'user_is_booker_logs_out_as_vendor_with_no_organisation_created',
                UserRoleStates.BOOKER.value,
            ),
            (
                'user_is_booker_logs_out_as_vendor_with_organisation_created',
                UserRoleStates.VENDOR.value,
            ),
            ('user_is_booker_logs_out_as_booker', UserRoleStates.BOOKER.value),
            (
                'user_is_team_member_logs_out_as_team_member',
                UserRoleStates.VENDOR.value,
            ),
            (
                'user_is_team_member_logs_out_as_booker',
                UserRoleStates.VENDOR.value,
            ),
        ],
    )
    async def test_restored_user_role(
        self, test_case, db_protocol_rollback, expected_restored_role
    ):
        conn = db_protocol_rollback.connection
        store = RestoredUserRole()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        deleted_auth_token_protocol = (
            await self._get_deleted_auth_token_protocol(test_case, conn)
        )
        store.input(deleted_auth_token_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, AccountProtocol)
        assert result.account
        account_id = result.account.account_id

        # check the user role is restored correctly
        assert (
            await conn.fetchval(
                """
            select account_state from account where account_id = $1;
            """,
                account_id,
            )
            == expected_restored_role
        )


@pytest.mark.asyncio
class TestDeletedAccount:
    @staticmethod
    async def _get_account(conn, test_case, vendor):
        account = None

        if test_case in (
            'user_is_vendor_and_has_organisation_created',
            'user_is_vendor_and_has_no_organisation_created',
        ):
            account = vendor

            if test_case == 'user_is_vendor_and_has_no_organisation_created':
                vendor.organisation_id = None
        elif test_case == 'user_is_booker':
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                and     a.account_state = 'BOOKER'::accountstates
                order by random()
                limit   1;
                """
            )
            assert account
            account = AccountModel(**account)

        return account

    @pytest.mark.parametrize(
        'test_case',
        [
            'user_is_vendor_and_has_organisation_created',
            'user_is_vendor_and_has_no_organisation_created',
            'user_is_booker',
        ],
    )
    async def test_deleted_account(
        self,
        test_case,
        db_protocol_rollback,  # conftest fixture
        web_app,  # conftest fixture
        get_vendor,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        account = await self._get_account(conn, test_case, get_vendor)

        mocked_aiohttp_request = make_mocked_request(
            'POST',
            '/',
            app=web_app,
        )
        mocked_aiohttp_request['account'] = account

        store = DeletedAccount(request=mocked_aiohttp_request)

        deleted_auth_token_protocol = DeletedAuthTokenProtocol(
            account_id=account.account_id, is_auth_token_deleted=True
        )
        store.input(deleted_auth_token_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, AccountProtocol)

        account_id = account.account_id

        if test_case not in ('user_is_vendor_and_has_organisation_created',):
            assert result.account

            # check the user is deleted
            updated_account = await conn.fetchrow(
                """
            select * from account where account_id = $1;
            """,
                account_id,
            )

            assert updated_account['is_deleted']
            old_email = account.email
            updated_email = updated_account['email']
            assert updated_email == f'deleted_{account_id}_{old_email}'
        else:
            assert not result.account
            assert not await conn.fetchval(
                """
                select is_deleted from account where account_id = $1;
                """,
                account_id,
            )


@pytest.mark.asyncio
class TestSpecificVendorAccountByBookingId:
    async def test_specific_vendor_account_by_booking_id(
        self, db_protocol_rollback
    ):
        conn = db_protocol_rollback.connection

        store = SpecificVendorAccountByBookingId()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        booking = await conn.fetchrow(
            """
                select  b.booking_id, o.organisation_id
                from    booking b
                join    organisation o on b.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    "role" r on aor.role_id = r.role_id
                join    account a on aor.account_id = a.account_id
                where   r.role_type = 'OWNER'::roletype
                order by random()
                limit   1;
            """
        )
        assert booking
        booking_id = booking.get('booking_id')
        organisation_id = booking.get('organisation_id')

        extracted_booking_id_protocol = ExtractedBookingIdProtocol(
            booking_id=booking_id
        )
        store.input(extracted_booking_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, AccountProtocol)
        assert result.account
        assert result.account.organisation_id == organisation_id


@pytest.mark.asyncio
class TestSpecificBookerAccountByBookingId:
    async def test_specific_booker_account_by_booking_id(
        self, db_protocol_rollback
    ):
        conn = db_protocol_rollback.connection

        store = SpecificBookerAccountByBookingId()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        booking = await conn.fetchrow(
            """
                select  b.booking_id, a.account_id
                from    booking b
                join    rel_booking_account rba on b.booking_id = rba.booking_id and rba.relation_type = 'booker'
                join    account a on rba.account_id = a.account_id
                order by random()
                limit   1;
            """
        )
        assert booking
        booking_id = booking.get('booking_id')
        booker_id = booking.get('account_id')

        extracted_booking_id_protocol = ExtractedBookingIdProtocol(
            booking_id=booking_id
        )
        store.input(extracted_booking_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, AccountProtocol)
        assert result.account
        assert result.account.account_id == booker_id
