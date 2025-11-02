"""
backend.tests.account.test_extractors
"""

import base64
import enum
import uuid

import pytest
from aiohttp.test_utils import make_mocked_request, make_mocked_coro
from pydantic import ValidationError

from backend.apps.account.extractors.extracted_account import (
    ExtractedNotificationAccount,
)
from backend.apps.account.extractors.extracted_account_id import (
    ExtractedAccountId,
)
from backend.apps.account.extractors.extracted_facebook_signed_request import (
    ExtractedFacebookSignedRequest,
)
from backend.apps.account.extractors.extracted_login import ExtractedLogin
from backend.apps.account.extractors.extracted_social_authorization_details import (
    ExtractedSocialAuthorizationDetails,
)
from backend.apps.account.extractors.extracted_social_network import (
    ExtractedSocialNetwork,
)
from backend.apps.account.extractors.extracted_social_registration_payload import (
    ExtractedSocialRegistrationPayload,
)
from backend.apps.account.extractors.extracted_token import (
    ExtractedAccessToken_,
    ExtractedQueryAccessToken,
    ExtractedRefreshToken,
    ExtractedEmailToken,
)
from backend.apps.account.extractors.extracted_token_phone import (
    ExtractedTokenPhone,
)
from backend.apps.account.extractors.extracted_user_role_state import (
    ExtractedUserRoleState,
)
from backend.apps.account.extractors.extracted_account_id import (
    ExtractedAccountId_,
)
from backend.apps.account.extractors.extracted_phone_code import (
    ExtractedPhoneCode,
)
from backend.apps.account.extractors.extracted_token import (
    ExtractedQueryToken,
)
from backend.apps.account.extractors.extracted_token_email import (
    ExtractedTokenEmail,
)
from backend.apps.account.extractors.extracted_account_registration_fields import (
    ExtractedAccountRegistrationFields,
)
from backend.apps.account.extractors.extracted_account_update_fields import (
    ExtractedAccountUpdateFields,
)
from backend.apps.account.extractors.extracted_websockets import (
    ExtractedWebsockets,
)
from backend.apps.account.extractors.protocols import (
    ExtractedWebsocketsProtocol,
    ExtractedAccountIdProtocol,
    PhoneCodeProtocol,
    ExtractedTokenProtocol,
    ExtractedTokenEmailProtocol,
    ExtractedAccountRegistrationFieldsProtocol,
    ExtractedAccountUpdateFieldsProtocol,
    ExtractedLoginProtocol,
    ExtractedUserRoleStateProtocol,
    ExtractedTokenPhoneProtocol,
    ExtractedSocialRegistrationPayloadProtocol,
    ExtractedSocialNetworkProtocol,
    ExtractedAccessTokenProtocol,
    ExtractedQueryAccessTokenProtocol,
    ExtractedRefreshTokenProtocol,
    ExtractedEmailTokenProtocol,
    ExtractedFacebookSignedRequestProtocol,
)
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.account.types import (
    UserRoleStates,
    LocaleType,
    AuthFlow,
    SocialNetworkType,
)
from backend.apps.base.protocols import (
    IntroProtocol,
    GraphIntroProtocol,
)
from backend.apps.calendar.extractors.protocols import (
    ExtractedNotificationDetailsProtocol,
)
from backend.apps.calendar.types import CalendarNotificationType
from backend.apps.calendar.validators.models import (
    CalendarNotificationDetailsModel,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import (
    JsonBadRequest,
    RequestDataError,
)
from backend.utils.graphql_request_context import GraphQLRequestContext


ACCOUNT_SIGNUP_FIELDS = {
    'email': '1234@asq.global',
    'first_name': 'tester',
    'last_name': 'test',
    'phone': {'formatted_number': '+31638060874', 'region_code': 'NL'},
    'is_subscribed': False,
}
VALID_ACCOUNT_UPDATE_FIELDS = {
    'email': '1234@asq.global',
    'first_name': 'tester',
    'last_name': 'test',
    'locale': 'NL',
    'phone': None,
    'account_state': UserRoleStates.BOOKER.value,
}
VALID_ACCOUNT_UPDATE_FIELDS_UPPERCASE = {
    'email': '1234@asq.global',
    'first_name': 'tester',
    'last_name': 'test',
    'locale': 'NL',
    'phone': None,
    'account_state': UserRoleStates.BOOKER.value,
}
OLD_EMAIL = '1234@asq.global'
NEW_EMAIL = '5678@asq.global'
VALID_TOKEN_WITHOUT_PADDING = 'ZjVmMGQ5ODkzNzU0NGQyN2IwNjBlNGY0MzZhYzliNTM6YWxla3NleS5icmVAZ21haWwuY29tOk5vbmU'
INVALID_TOKEN = 'ljsfbglfjalzxlfdasjfljskd823764'


def generate_token(old_email, new_email):
    return base64.b64encode(
        f'{uuid.uuid4().hex}:{old_email}:{new_email}'.encode()
    ).decode()


async def get_intro_protocol(
    _redis=None,
    token=None,
    _id=None,
    code=None,
    fake=False,
):
    class _Account:
        account_id = _id

    req = make_mocked_request(
        'GET',
        '/',
        match_info={'account_id': _id, 'code': code, 'token': token},
    )
    if _redis is not None:
        req.app['redis'] = _redis

    req['account'] = None if fake else _Account()
    req.app['websockets'] = {}
    return IntroProtocol(request=req)


def get_post_intro_protocol(fields):
    def _json():
        return fields

    req = make_mocked_request('POST', '/')
    req.json = make_mocked_coro(_json())
    return IntroProtocol(request=req)


def get_intro_protocol_with_fake_method(**kwargs):
    req = make_mocked_request('GET', '/')
    return IntroProtocol(request=req)


def get_extracted_query_token_protocol(token):
    return ExtractedTokenProtocol(token=token)


@pytest.mark.asyncio
class TestExtractedLogin:
    @staticmethod
    def _get_intro_protocol(login):
        req = make_mocked_request('POST', '/')

        def json_():
            return {'login': login}

        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'login,expected_error,expected_login',
        [
            # Valid email
            (
                'person_1@asq.global',
                not_raises(Exception),
                'person_1@asq.global',
            ),
            # Valid email in uppercase - must return lowercase
            (
                'PERSON_1@asq.global',
                not_raises(Exception),
                'person_1@asq.global',
            ),
            # Valid phone number
            ('+380500500505', not_raises(Exception), '+380500500505'),
            # Valid phone object
            (
                {
                    'formatted_number': '+380500500505',
                    'region_code': 'UA',
                    'phone_usage_type': 'LOGIN',
                },
                not_raises(Exception),
                '+380500500505',
            ),
            # Invalid phone object
            (
                {
                    'formatted_number': '+38500505',
                    'region_code': 'UA',
                    'phone_usage_type': 'LOGIN',
                },
                pytest.raises(JsonBadRequest),
                '+380500500505',
            ),
        ],
    )
    async def test_extracted_login(
        self, login, expected_error, expected_login
    ):
        extractor = ExtractedLogin()

        intro_protocol = self._get_intro_protocol(login)
        extractor.input(intro_protocol)

        with expected_error:
            result = await extractor.output()

            assert isinstance(result, ExtractedLoginProtocol)
            assert result.login == expected_login


@pytest.mark.asyncio
class TestExtractors:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')

        def json_():
            fields = ACCOUNT_SIGNUP_FIELDS.copy()

            if test_case == 'valid_request_with_uppercase_email':
                fields['email'] = fields['email'].upper()
            elif test_case == 'field_code_injection_with_script':
                fields['first_name'] = '<script>alert("test")</script>'
            elif test_case == 'field_code_injection_with_html':
                fields['first_name'] = '<div>test</div>'
            elif test_case == 'field_code_injection_with_css':
                fields['first_name'] = '<style>div{color:red;}</style>'
            elif test_case == 'first_name_long':
                fields['first_name'] = 'a' * 100
            return fields

        if test_case != 'invalid_request':
            req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_request', not_raises(JsonBadRequest)),
            ('valid_request_with_uppercase_email', not_raises(JsonBadRequest)),
            ('invalid_request', pytest.raises(JsonBadRequest)),
            (
                'field_code_injection_with_script',
                pytest.raises(JsonBadRequest),
            ),
            ('field_code_injection_with_html', pytest.raises(JsonBadRequest)),
            ('field_code_injection_with_css', pytest.raises(JsonBadRequest)),
            ('first_name_long', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_extracted_account_registration_fields(
        self, test_case, expected_error
    ):
        extracted_account = ExtractedAccountRegistrationFields()

        intro_protocol = self._get_intro_protocol(test_case)
        extracted_account.input(intro_protocol)

        with expected_error:
            result = await extracted_account.output()

            assert isinstance(
                result, ExtractedAccountRegistrationFieldsProtocol
            )
            assert result.account_registration_fields.email
            assert (
                result.account_registration_fields.email
                == ACCOUNT_SIGNUP_FIELDS['email'].lower()
            )

    @pytest.mark.parametrize(
        'extractor_class,request_account_id,is_fake,expected_error',
        [
            # ExtractedAccountId_, valid account_id in request query
            (ExtractedAccountId_, 1, True, not_raises(JsonBadRequest)),
            # ExtractedAccountId_, invalid account_id in request query
            (ExtractedAccountId_, 'one', True, pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_account_id(
        self,
        extractor_class,
        request_account_id,
        is_fake,
        expected_error,
        redis,
    ):
        extractor = extractor_class()

        valid_token = generate_token(OLD_EMAIL, NEW_EMAIL)
        intro_protocol = await get_intro_protocol(
            redis, _id=request_account_id, fake=is_fake, token=valid_token
        )
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedAccountIdProtocol)
            assert hasattr(result, 'account_id')

            if request_account_id:
                assert result.account_id == request_account_id
            else:
                assert not result.account_id

    @pytest.mark.parametrize(
        'code,expected_error',
        [
            # Valid code
            ('5555', not_raises(ValidationError)),
            # Valid code with leading zeros
            ('0055', not_raises(ValidationError)),
            # Invalid code
            ('5a5a', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_phone_code(self, code, expected_error, redis):
        extracted_phone_code = ExtractedPhoneCode()

        valid_token = generate_token(OLD_EMAIL, NEW_EMAIL)
        intro_protocol = await get_intro_protocol(
            redis, code=code, token=valid_token
        )
        extracted_phone_code.input(intro_protocol)
        assert extracted_phone_code.is_active()

        with expected_error:
            result = await extracted_phone_code.output()

            assert isinstance(result, PhoneCodeProtocol)
            assert result.verification_code == code

    async def test_extracted_websockets(self, redis):
        extracted_websockets = ExtractedWebsockets()

        intro_protocol = await get_intro_protocol(redis)
        extracted_websockets.input(intro_protocol)
        assert extracted_websockets.is_active()
        result = await extracted_websockets.output()

        assert isinstance(result, ExtractedWebsocketsProtocol)
        assert hasattr(result, 'websockets')
        assert result.websockets == {}

    @pytest.mark.parametrize(
        'token,old_email,new_email,expected_error',
        [
            # With valid token
            (None, OLD_EMAIL, NEW_EMAIL, not_raises(ValidationError)),
            # With valid token (but without padding `=`) -- padding must be added
            (
                VALID_TOKEN_WITHOUT_PADDING,
                None,
                None,
                not_raises(ValidationError),
            ),
            # With invalid token (not a valid base64 string)
            (INVALID_TOKEN, None, None, pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_extracted_query_token(
        self, redis, token, old_email, new_email, expected_error
    ):
        extracted_token = ExtractedQueryToken()

        if not token:
            token = generate_token(old_email, new_email)
        intro_protocol = await get_intro_protocol(_redis=redis, token=token)
        extracted_token.input(intro_protocol)
        assert extracted_token.is_active()

        with expected_error:
            result = await extracted_token.output()
            assert isinstance(result, ExtractedTokenProtocol)
            assert result.token

    @pytest.mark.parametrize(
        'old_email,new_email,expected_error',
        [
            # Token with valid emails
            (
                OLD_EMAIL,
                NEW_EMAIL,
                not_raises(ValidationError),
            ),
            # Token with invalid emails
            (
                'not_valid_email',
                'not_valid_email_again',
                pytest.raises(ValidationError),
            ),
            # Token with valid old email and None as new_email
            (
                OLD_EMAIL,
                None,
                not_raises(ValidationError),
            ),
        ],
    )
    async def test_extracted_token_email(
        self, old_email, new_email, expected_error
    ):
        extracted_email = ExtractedTokenEmail()

        token = generate_token(old_email, new_email)
        extracted_token_protocol = get_extracted_query_token_protocol(token)
        extracted_email.input(extracted_token_protocol)
        assert extracted_email.is_active()

        with expected_error:
            result = await extracted_email.output()
            assert isinstance(result, ExtractedTokenEmailProtocol)
            assert result.old_email == old_email
            assert result.new_email == new_email

    @pytest.mark.parametrize(
        'phone,expected_error',
        [
            (
                '+380660000001',
                not_raises(Exception),
            ),
            (
                '',
                pytest.raises(ValidationError),
            ),
        ],
    )
    async def test_extracted_token_phone(self, phone, expected_error):
        extracted_phone = ExtractedTokenPhone()

        token = base64.b64encode(
            f'{uuid.uuid4().hex}:{phone}'.encode()
        ).decode()
        extracted_token_protocol = get_extracted_query_token_protocol(token)
        extracted_phone.input(extracted_token_protocol)
        assert extracted_phone.is_active()

        with expected_error:
            result = await extracted_phone.output()
            assert isinstance(result, ExtractedTokenPhoneProtocol)
            assert result.phone == phone

    @pytest.mark.parametrize(
        'update_fields,get_intro_func,expected_error',
        [
            # Valid update fields and valid request method
            (
                VALID_ACCOUNT_UPDATE_FIELDS,
                get_post_intro_protocol,
                not_raises(RequestDataError),
            ),
            # Valid update fields and invalid request method
            (
                VALID_ACCOUNT_UPDATE_FIELDS,
                get_intro_protocol_with_fake_method,
                pytest.raises(JsonBadRequest),
            ),
            # Valid update fields with uppercase email
            (
                VALID_ACCOUNT_UPDATE_FIELDS_UPPERCASE,
                get_post_intro_protocol,
                not_raises(RequestDataError),
            ),
        ],
    )
    async def test_extracted_account_update_fields(
        self, update_fields, expected_error, get_intro_func
    ):
        extracted_update_fields = ExtractedAccountUpdateFields()

        post_intro_protocol = get_intro_func(fields=update_fields)
        extracted_update_fields.input(post_intro_protocol)
        assert extracted_update_fields.is_active()

        with expected_error:
            result = await extracted_update_fields.output()
            assert isinstance(result, ExtractedAccountUpdateFieldsProtocol)
            assert result.account_update_fields

            # check the email is always extracted in lowercase
            assert (
                result.account_update_fields.get('email')
                == update_fields['email'].lower()
            )


@pytest.mark.asyncio
class TestExtractedAccountId:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        context = {}

        if test_case == 'id_in_request':
            req['account_id'] = 1
        elif test_case == 'id_in_context':
            context['account_id'] = 1
        else:
            req['input'] = {'account_id': 1}
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case', ['id_in_request', 'id_in_context', 'id_in_input']
    )
    async def test_extracted_account_id(self, test_case):
        extractor = ExtractedAccountId()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedAccountIdProtocol)
        assert result.account_id == 1


@pytest.mark.asyncio
class TestExtractedUserRoleState:
    @staticmethod
    def _get_intro_protocol(role_state):
        req = make_mocked_request('POST', '/')
        req['role_state'] = role_state
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'role_state,expected_error',
        [
            # Valid role state
            (UserRoleStates.VENDOR.value, not_raises(ValidationError)),
            # Invalid role state
            ('UNKNOWN', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_user_role_state(self, role_state, expected_error):
        extracted = ExtractedUserRoleState()

        intro_protocol = self._get_intro_protocol(role_state)
        extracted.input(intro_protocol)
        assert extracted.is_active()

        with expected_error:
            result = await extracted.output()
            assert isinstance(result, ExtractedUserRoleStateProtocol)
            assert result.role_state == role_state


@pytest.mark.asyncio
class TestExtractedSocialRegistrationPayload:
    @staticmethod
    def _get_intro_protocol(test_case):
        method = 'GET' if test_case == 'get_method' else 'POST'

        def json_():
            return {
                'token': '3276iyhgsdnbgdsghdsjglsgggsggsggg',
                'account_state': UserRoleStates.VENDOR.value,
                'locale': LocaleType.EN.value
                if test_case != 'missing_locale'
                else None,
                'auth_flow': None,
            }

        req = make_mocked_request(method, '/')

        if test_case != 'get_method':
            req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('get_method', pytest.raises(JsonBadRequest)),
            ('valid_post_method', not_raises(Exception)),
            ('missing_locale', not_raises(Exception)),
        ],
    )
    async def test_extracted_social_registration_payload(
        self, test_case, expected_error
    ):
        extractor = ExtractedSocialRegistrationPayload()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(
                result, ExtractedSocialRegistrationPayloadProtocol
            )
            assert result.registration_payload.token
            assert bool(result.registration_payload.locale) == (
                test_case != 'missing_locale'
            )
            assert result.registration_payload.account_state
            assert not result.registration_payload.auth_flow


class ExtractedSocialNetworkTestCase(enum.Enum):
    VALID_REQUEST = enum.auto()
    NO_NETWORK_PARAMETER = enum.auto()
    UNKNOWN_NETWORK = enum.auto()


@pytest.mark.asyncio
class TestExtractedSocialNetwork:
    @staticmethod
    def _get_intro_protocol(test_case):
        network = SocialNetworkType.GOOGLE.value
        if test_case == ExtractedSocialNetworkTestCase.NO_NETWORK_PARAMETER:
            network = None
        elif test_case == ExtractedSocialNetworkTestCase.UNKNOWN_NETWORK:
            network = 'pinterest'

        req = make_mocked_request('GET', '/', match_info={'network': network})
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                ExtractedSocialNetworkTestCase.VALID_REQUEST,
                not_raises(Exception),
            ),
            (
                ExtractedSocialNetworkTestCase.NO_NETWORK_PARAMETER,
                pytest.raises(ValidationError),
            ),
            (
                ExtractedSocialNetworkTestCase.UNKNOWN_NETWORK,
                pytest.raises(ValidationError),
            ),
        ],
    )
    async def test_extracted_social_network(self, test_case, expected_error):
        extractor = ExtractedSocialNetwork()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedSocialNetworkProtocol)
            assert result.network


@pytest.mark.asyncio
class TestExtractedAccessToken:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('GET', '/')

        if test_case == 'has_access_token_in_request':
            req['access_token'] = '5fdaa598-d29c-4c53-9467-6a4a40dff682'

        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('has_access_token_in_request', not_raises(Exception)),
            ('has_no_access_token_in_request', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_extracted_access_token(self, test_case, expected_error):
        extractor = ExtractedAccessToken_()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedAccessTokenProtocol)
            assert result.access_token


@pytest.mark.asyncio
class TestExtractedRefreshToken:
    @staticmethod
    def _get_intro_protocol(test_case):
        def _json():
            return (
                {'token': '5fdaa598-d29c-4c53-9467-6a4a40dff682'}
                if test_case == 'has_refresh_token_in_request_body'
                else {}
            )

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(_json())

        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('has_refresh_token_in_request_body', not_raises(Exception)),
            (
                'has_no_refresh_token_in_request_body',
                pytest.raises(ValidationError),
            ),
        ],
    )
    async def test_extracted_refresh_token(self, test_case, expected_error):
        extractor = ExtractedRefreshToken()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedRefreshTokenProtocol)
            assert result.token


@pytest.mark.asyncio
class TestExtractedQueryAccessToken:
    @staticmethod
    def _get_intro_protocol(test_case):
        token = None

        if test_case == 'has_access_token_in_query':
            token = '5fdaa598-d29c-4c53-9467-6a4a40dff682'

        req = make_mocked_request('GET', '/', match_info={'token': token})
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('has_access_token_in_query', not_raises(Exception)),
            ('has_no_access_token_in_query', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_query_access_token(
        self, test_case, expected_error
    ):
        extractor = ExtractedQueryAccessToken()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedQueryAccessTokenProtocol)
            assert result.token


@pytest.mark.asyncio
class TestExtractedEmailToken:
    @staticmethod
    async def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        context = {}
        email_token = 'asdfghjkl'

        if test_case == 'email_token_in_request':
            req['email_token'] = email_token
        elif test_case == 'email_token_in_context':
            context = {'email_token': email_token}
        elif test_case == 'not_valid_token':
            context = {'email_token': f'{email_token}11'}

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('email_token_in_request', not_raises(Exception)),
            ('email_token_in_context', not_raises(Exception)),
            ('no_email_token', pytest.raises(ValidationError)),
            ('not_valid_token', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_email_token(self, test_case, expected_error):
        extractor = ExtractedEmailToken()

        graph_intro_protocol = await self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedEmailTokenProtocol)
            assert result.email_token


@pytest.mark.asyncio
class TestExtractedSocialAuthorizationDetails:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        context = {}
        network = 'facebook'

        req['social_network'] = network

        if test_case == 'signup_request':
            req['auth_flow'] = AuthFlow.SIGNUP.value
        elif test_case == 'unknown_auth_flow_name':
            req['auth_flow'] = 'UNKNOWN_FLOW'
        elif test_case == 'unknown_social_network_name':
            req['social_network'] = 'twitter'
        elif test_case == 'login_request':
            req['auth_flow'] = AuthFlow.LOGIN.value

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('login_request', not_raises(Exception)),
            ('signup_request', not_raises(Exception)),
            ('no_auth_flow_provided', not_raises(Exception)),
            ('unknown_auth_flow_name', pytest.raises(ValidationError)),
            ('unknown_social_network_name', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_social_authentication_details(
        self, test_case, expected_error
    ):
        extractor = ExtractedSocialAuthorizationDetails()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedSocialNetworkProtocol)

            if test_case == 'no_auth_flow_provided':
                assert not result.auth_flow
            else:
                assert (
                    result.auth_flow == AuthFlow.LOGIN
                    if test_case != 'signup_request'
                    else AuthFlow.SIGNUP
                )
            assert result.network


TEST_SIGNED_REQUEST = (
    u''
    'mnrG8Wc9CH_rh-GCqq97GFAPOh6AY7cMO8IYVKb6Pa4.eyJhbGdvcml0aG0iOi'
    'JITUFDLVNIQTI1NiIsImV4cGlyZXMiOjAsImlzc3VlZF9hdCI6MTMwNjE3OTkw'
    'NCwib2F1dGhfdG9rZW4iOiIxODEyNTk3MTE5MjUyNzB8MTU3MGE1NTNhZDY2MD'
    'U3MDVkMWI3YTVmLjEtNDk5NzI5MTI5fDhYcU1SaENXREt0cEctaV96UmtIQkRT'
    'c3FxayIsInVzZXIiOnsiY291bnRyeSI6Im5vIiwibG9jYWxlIjoiZW5fVVMiLC'
    'JhZ2UiOnsibWluIjoyMX19LCJ1c2VyX2lkIjoiNDk5NzI5MTI5In0'
)


@pytest.mark.asyncio
class TestExtractedFacebookSignedRequest:
    @staticmethod
    def _get_intro_protocol(test_case):
        def _json():
            return (
                {}
                if test_case == 'empty_signed_request'
                else {'signed_request': TEST_SIGNED_REQUEST}
            )

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(_json())

        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_signed_request', not_raises(Exception)),
            ('empty_signed_request', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_extracted_facebook_signed_request(
        self, test_case, expected_error
    ):
        extractor = ExtractedFacebookSignedRequest()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedFacebookSignedRequestProtocol)

            assert result.signed_request


@pytest.mark.asyncio
class TestExtractedNotificationAccount:
    @staticmethod
    async def _get_extracted_notification_details_protocol(
        test_case, account_id
    ):
        callback_url = (
            'https://asq.global'
            if test_case == 'invalid_notification_callback_url'
            else f'https://asq.global/api/calendar/notification/{account_id}/'
        )

        notification_details = {
            'notification': {
                'type': CalendarNotificationType.VERIFICATION.value,
                'changes_since': None,
            },
            'channel': {
                'channel_id': 'randon_channel_id',
                'callback_url': callback_url,
                'filters': {},
                'scheduling_conversations': {},
            },
        }

        return ExtractedNotificationDetailsProtocol(
            notification_details=CalendarNotificationDetailsModel(
                **notification_details
            )
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'notification_callback_url_with_valid_account_id',
            'notification_callback_url_with_invalid_account_id',
            'invalid_notification_callback_url',
        ],
    )
    async def test_extracted_notification_account(
        self, db_protocol_rollback, account_protocol, test_case
    ):
        account_id = (
            999999
            if test_case == 'notification_callback_url_with_invalid_account_id'
            else account_protocol.account.account_id
        )
        extractor = ExtractedNotificationAccount()

        extractor.input(db_protocol_rollback)
        assert not extractor.is_active()

        extracted_notification_details_protocol = (
            await self._get_extracted_notification_details_protocol(
                test_case, account_id
            )
        )
        extractor.input(extracted_notification_details_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, AccountProtocol)
        assert bool(result.account) == (
            test_case == 'notification_callback_url_with_valid_account_id'
        )
