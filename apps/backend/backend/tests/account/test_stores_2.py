"""
backend.tests.account.test_stores_2
"""

import datetime
import json
import socket
import time

import pytest
from aiohttp.test_utils import make_mocked_request
from mock import Mock, PropertyMock
from multidict._multidict import CIMultiDict

from backend.apps.account.extractors.protocols import (
    ExtractedWebsocketsProtocol,
    ExtractedAccountIdProtocol,
    PhoneCodeProtocol,
    ExtractedTokenEmailProtocol,
    ExtractedAccountRegistrationFieldsProtocol,
    ExtractedLoginProtocol,
    ExtractedVerificationMethodProtocol,
    ExtractedUserRoleStateProtocol,
    ExtractedTokenPhoneProtocol,
)
from backend.apps.account.stores.auth_token import AuthToken
from backend.apps.account.stores.created_account import CreatedAccount
from backend.apps.account.stores.resent_verification import ResentVerification
from backend.apps.account.stores.specific_account import (
    SpecificAccountByEmail,
    SpecificAccountById,
)
from backend.apps.account.stores.switched_role_state import SwitchedRoleState
from backend.apps.account.stores.updated_account import UpdatedAccount
from backend.apps.account.stores.verified_email import VerifiedEmail
from backend.apps.account.stores.verified_phone import VerifiedPhone
from backend.apps.account.stores.verified_phone_with_link import (
    VerifiedPhoneWithLink,
)
from backend.apps.account.stores.protocols import (
    AccountProtocol,
    AuthTokenProtocol,
    ResentVerificationProtocol,
)
from backend.apps.account.types import (
    UserRoleStates,
    UserEventPermissionType,
)
from backend.apps.account.validators.models import (
    AccountUpdateModel,
    RegistrationInputModel,
)
from backend.apps.account.validators.protocols import (
    ValidAccountUpdateFieldsProtocol,
)
from backend.main import settings
from backend.tests.conftest import not_raises
from backend.utils.exceptions import (
    JsonBadRequest,
    NotFoundError,
    RecordCreatingError,
    TooManyRequestsError,
    RequestDataError,
)


ACCOUNT_REGISTRATION_FIELDS = {
    'email': '1234@asq.global',
    'first_name': 'tester',
    'last_name': 'test',
    'phone': {'formatted_number': '+31638060874', 'region_code': 'NL'},
    'is_subscribed': False,
}


@pytest.mark.asyncio
class TestSpecificAccountById:
    @pytest.mark.parametrize(
        'is_id_valid,expected_error',
        [
            (True, not_raises(Exception)),
            (False, pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_account_by_id(
        self, db_protocol_rollback, is_id_valid, expected_error
    ):
        conn = db_protocol_rollback.connection

        store = SpecificAccountById()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        account_id = (
            await conn.fetchval(
                """
            select   a.account_id
            from    account a
            join    image i on i.entity_id = a.account_id and i.entity_type = 'ACCOUNT'::imageentitytypes
            order   by random()
            limit   1;
            """,
            )
            if is_id_valid
            else 999999
        )

        extracted_account_id_protocol = ExtractedAccountIdProtocol(
            account_id=account_id
        )
        store.input(extracted_account_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, AccountProtocol)
            assert result.account
            assert result.account.avatar_image
            assert result.account.event_permissions


@pytest.mark.asyncio
class TestSpecificAccountByEmail:
    @pytest.mark.parametrize(
        'email,new_email,expected_error',
        [
            (
                # Valid emails
                None,  # valid old email is fetched from DB
                None,
                not_raises(NotFoundError),
            ),
            # Invalid email
            ('invalid@email.com', None, pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_account_by_email(
        self, db_protocol_rollback, email, new_email, expected_error
    ):
        conn = db_protocol_rollback.connection

        store = SpecificAccountByEmail()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if email is None:
            email = await conn.fetchval(
                """
                select email from account limit 1;
                """,
            )

        extracted_token_email_protocol = ExtractedTokenEmailProtocol(
            old_email=email, new_email=new_email
        )
        store.input(extracted_token_email_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, AccountProtocol)
            assert result.account


@pytest.mark.asyncio
class TestVerifiedPhoneWithLink:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('new_phone_submitted_by_code', not_raises(Exception)),
            ('request_from_prerender_crawler', not_raises(Exception)),
            ('old_phone_verified', pytest.raises(JsonBadRequest)),
            ('user_is_not_pending_for_update', not_raises(Exception)),
            ('websockets_closed', not_raises(Exception)),
        ],
    )
    async def test_verified_phone_with_link(
        self,
        db_protocol_rollback,  # conftest fixture
        web_app,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
        expected_error,
    ):
        headers = CIMultiDict()

        if test_case == 'request_from_prerender_crawler':
            prerender_user_agent = (
                'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/98.0.4758.80 '
                'Safari/537.36 Prerender (+https://github.com/prerender/prerender)'
            )

            headers.add('User-Agent', prerender_user_agent)

        mocked_aiohttp_request = make_mocked_request(
            'POST',
            '/',
            app=web_app,
            headers=headers,
        )
        cache = mocked_aiohttp_request.app['redis']
        phone = '+380500500505'
        cache_data = {
            'phone': '+380500500505',
            'account': {
                'account_id': account_protocol.account.account_id,
                'is_pending_update': True,
                'phone': '+380500500505',
                'phone_verified': True,
            },
        }
        if test_case == 'old_phone_verified':
            cache_data = {}
        elif test_case == 'user_is_not_pending_for_update':
            cache_data['account']['is_pending_update'] = False

        store = VerifiedPhoneWithLink(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        key = f'verification_request:phone:{phone}'
        await cache.set(key, json.dumps(cache_data))

        mock_socket = Mock(spec=socket.socket)
        mock_socket.closed = PropertyMock(
            return_value=test_case == 'websockets_closed'
        )

        extracted_websockets = ExtractedWebsocketsProtocol(
            websockets={
                str(account_protocol.account.account_id): {mock_socket}
            }
        )
        store.input(extracted_websockets)
        assert not store.is_active()

        token_phone_protocol = ExtractedTokenPhoneProtocol(phone=phone)
        store.input(token_phone_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, AccountProtocol)

            if test_case != 'request_from_prerender_crawler':
                assert result.account
                assert result.account.phone_verified
            else:
                assert not result.account


@pytest.mark.asyncio
class TestVerifiedEmail:
    @pytest.mark.parametrize(
        'test_case',
        [
            'new_email_verification',
            'old_email_verification',
            'new_email_the_same_as_old',
            'websockets_closed',
        ],
    )
    async def test_verified_email(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        new_email = (
            None if test_case == 'old_email_verification' else 'new@asq.global'
        )

        store = VerifiedEmail(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        store.input(account_protocol)
        assert not store.is_active()

        mock_socket = Mock(spec=socket.socket)
        mock_socket.closed = PropertyMock(
            return_value=test_case == 'websockets_closed'
        )

        extracted_websockets = ExtractedWebsocketsProtocol(
            websockets={
                str(account_protocol.account.account_id): {mock_socket}
            }
        )
        store.input(extracted_websockets)
        assert not store.is_active()

        old_email = account_protocol.account.email

        if test_case == 'new_email_the_same_as_old':
            new_email = old_email

        token_email_protocol = ExtractedTokenEmailProtocol(
            old_email=old_email, new_email=new_email
        )
        store.input(token_email_protocol)
        assert store.is_active()

        result = await store.output()

        assert isinstance(result, AccountProtocol)
        assert result.account
        assert (
            result.account.email == new_email
            if test_case == 'new_email_verification'
            else old_email
        )
        assert result.account.email_verified
        assert not result.account.is_pending_update

        # check the welcome_email is sent only for the first user registration
        assert bool(mocked_aiohttp_request.app['nats'].task) == (
            test_case
            in ('new_email_the_same_as_old', 'old_email_verification')
        )


@pytest.mark.asyncio
class TestVerifiedPhone:
    @staticmethod
    def _get_phone_code_protocol(code):
        return PhoneCodeProtocol(verification_code=code)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('happy_path', not_raises(Exception)),
            ('user_is_not_pending_for_update', not_raises(Exception)),
            ('invalid_code', pytest.raises(JsonBadRequest)),
            ('no_phone_number_in_cache', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_verified_phone(
        self,
        db_connected_protocol,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
        expected_error,
    ):
        cache = mocked_aiohttp_request.app['redis']
        conn = db_connected_protocol.connection
        phone_code = 5555
        phone_code_to_check = (
            6666 if test_case == 'invalid_code' else phone_code
        )
        cache_data = {
            'phone': '+380500500505',
            'account': {
                'account_id': account_protocol.account.account_id,
                'is_pending_update': True,
            },
        }
        if test_case == 'invalid_code':
            cache_data = {}
        elif test_case == 'no_phone_number_in_cache':
            cache_data.pop('phone')
        elif test_case == 'user_is_not_pending_for_update':
            cache_data['phone'] = '+380500500505'
            cache_data['account']['is_pending_update'] = False

        store = VerifiedPhone(request=mocked_aiohttp_request)

        store.input(db_connected_protocol)
        assert not store.is_active()

        key = f'phone_code:{phone_code}'
        await cache.set(key, json.dumps(cache_data))

        phone_code_protocol = self._get_phone_code_protocol(
            str(phone_code_to_check)
        )
        store.input(phone_code_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, AccountProtocol)
            assert result.account
            assert result.account.phone_verified

            # check the phone number was updated successfully
            updated_account = await conn.fetchrow(
                """
                select * from account where account_id = $1
                """,
                account_protocol.account.account_id,
            )

            if test_case != 'user_is_not_pending_for_update':
                assert updated_account['phone'] == cache_data['phone']
            assert not updated_account['is_pending_update']


@pytest.mark.asyncio
class TestUpdatedAccount:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('update_user_email', not_raises(Exception)),
            ('update_user_phone', not_raises(Exception)),
            ('update_both_email_and_phone', not_raises(Exception)),
        ],
    )
    async def test_updated_account(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
        expected_error,
    ):
        store = UpdatedAccount(request=mocked_aiohttp_request)

        update_fields = {
            'first_name': 'tester',
            'last_name': 'test',
            'locale': 'NL',
            'account_state': UserRoleStates.BOOKER.value,
            'email': 'new@asq.global',
            'phone': '+380500000000',
        }
        if test_case == 'update_user_email':
            update_fields['phone'] = None
        elif test_case == 'update_user_phone':
            update_fields['email'] = None

        valid_update_fields_protocol = ValidAccountUpdateFieldsProtocol(
            account_update_fields=AccountUpdateModel(**update_fields)
        )
        store.input(valid_update_fields_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        store.input(account_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, AccountProtocol)
            assert result.account

            # check the email/phone was not updated before verifying
            # and other pending fields were updated
            if test_case in (
                'update_user_email',
                'update_both_email_and_phone',
            ):
                assert result.account.email != update_fields['email']
                assert not result.account.email_verified
            elif test_case in (
                'update_user_phone',
                'update_both_email_and_phone',
            ):
                assert result.account.phone != update_fields['phone']
                assert not result.account.phone_verified

            assert result.account.first_name == update_fields.get('first_name')
            assert result.account.last_name == update_fields.get('last_name')
            assert result.account.is_pending_update

            assert result.account.account_state == UserRoleStates.BOOKER.value


@pytest.mark.asyncio
class TestSwitchedRoleState:
    @staticmethod
    async def _get_account_id(db_protocol_rollback):
        conn = db_protocol_rollback.connection
        account_id = await conn.fetchval(
            """
            select account_id from account order by random() limit 1;
            """
        )
        assert account_id
        return account_id

    @pytest.mark.parametrize(
        'is_account_fake,expected_error',
        [
            # Valid account ID
            (False, not_raises(NotFoundError)),
            # Invalid account ID
            (True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_switched_role_state(
        self, db_protocol_rollback, is_account_fake, expected_error
    ):
        store = SwitchedRoleState()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_user_role_state_protocol = ExtractedUserRoleStateProtocol(
            role_state=UserRoleStates.VENDOR
        )
        store.input(extracted_user_role_state_protocol)
        assert not store.is_active()

        account_id = (
            999999
            if is_account_fake
            else await self._get_account_id(db_protocol_rollback)
        )

        account_id_protocol = ExtractedAccountIdProtocol(account_id=account_id)
        store.input(account_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, AccountProtocol)
            assert result.account


@pytest.mark.asyncio
class TestCreatedAccount:
    @staticmethod
    async def _get_extracted_registration_fields(
        conn, test_case, account_protocol
    ):
        fields = ACCOUNT_REGISTRATION_FIELDS.copy()

        if test_case == 'capitalized_email':
            fields['email'] = 'Capitalized@asq.global'
        elif test_case == 'uppercase_email':
            fields['email'] = 'UPPERCASE@asq.global'

        if test_case == 'duplicated_email':
            fields['email'] = account_protocol.account.email
        elif test_case == 'update_not_verified_email_with_phone_login':
            phone_number = await conn.fetchval(
                """
                update  account a
                set     phone = '+380500000000'
                ,       email_verified = false
                where   a.account_id = $1
                returning a.phone;
                """,
                account_protocol.account.account_id,
            )
            assert phone_number
            fields['phone']['formatted_number'] = phone_number
            fields['first_name'] = account_protocol.account.first_name
            fields['last_name'] = account_protocol.account.last_name
            fields['account_state'] = account_protocol.account.account_state
        elif test_case == 'duplicated_phone':
            phone_number = await conn.fetchval(
                """
                update  account a
                set     phone = '+380500000000'
                where   a.account_id = $1
                returning a.phone;
                """,
                account_protocol.account.account_id,
            )
            assert phone_number
            fields['phone']['formatted_number'] = phone_number

        return ExtractedAccountRegistrationFieldsProtocol(
            account_registration_fields=RegistrationInputModel(**fields)
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('lowercase_email', not_raises(Exception)),
            ('capitalized_email', not_raises(Exception)),
            ('uppercase_email', not_raises(Exception)),
            ('duplicated_email', pytest.raises(RecordCreatingError)),
            ('duplicated_phone', pytest.raises(RecordCreatingError)),
            (
                'update_not_verified_email_with_phone_login',
                not_raises(Exception),
            ),
            (
                'user_allowed_to_set_space_booking_type',
                not_raises(Exception),
            ),
            pytest.param(
                'user_is_not_allowed_to_set_space_booking_type',
                not_raises(Exception),
                marks=pytest.mark.skip(
                    reason='Enable when booking type selection rule is enabled'
                ),
            ),
            (
                'user_allowed_to_activate_spaces_without_sync',
                not_raises(Exception),
            ),
            pytest.param(
                'user_is_not_allowed_to_activate_spaces_without_sync',
                not_raises(Exception),
                marks=pytest.mark.skip(
                    reason='Enable when mandatory calendar sync rule is enabled'
                ),
            ),
            (
                'user_allowed_to_cancel_paid_bookings',
                not_raises(Exception),
            ),
            (
                'user_is_not_allowed_to_cancel_paid_bookings',
                not_raises(Exception),
            ),
        ],
    )
    async def test_created_account(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        cache = mocked_aiohttp_request.app['redis']
        settings.USER_EVENT_PERMISSION_START_DATES = {
            UserEventPermissionType.ALLOWED_TO_ACTIVATE_SPACES_WITHOUT_SYNC: (
                f'{(datetime.datetime.now() + datetime.timedelta(days=1)):%Y-%m-%d %H:%M}'
            ),
            UserEventPermissionType.ALLOWED_TO_SET_SPACE_BOOKING_TYPES: (
                f'{(datetime.datetime.now() + datetime.timedelta(days=1)):%Y-%m-%d %H:%M}'
            ),
        }
        if test_case == 'user_is_not_allowed_to_set_space_booking_type':
            settings.USER_EVENT_PERMISSION_START_DATES[
                UserEventPermissionType.ALLOWED_TO_SET_SPACE_BOOKING_TYPES
            ] = f'{(datetime.datetime.now() - datetime.timedelta(days=1)):%Y-%m-%d %H:%M}'
        elif (
            test_case == 'user_is_not_allowed_to_activate_spaces_without_sync'
        ):
            settings.USER_EVENT_PERMISSION_START_DATES[
                UserEventPermissionType.ALLOWED_TO_ACTIVATE_SPACES_WITHOUT_SYNC
            ] = f'{(datetime.datetime.now() - datetime.timedelta(days=1)):%Y-%m-%d %H:%M}'
        elif test_case == 'user_allowed_to_cancel_paid_bookings':
            settings.USER_EVENT_PERMISSION_START_DATES[
                UserEventPermissionType.ALLOWED_TO_CANCEL_PAID_BOOKINGS_AS_VENDOR
            ] = f'{(datetime.datetime.now() + datetime.timedelta(days=1)):%Y-%m-%d %H:%M}'

        store = CreatedAccount(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        key = f"verification_request:email:{ACCOUNT_REGISTRATION_FIELDS.get('email')}"
        await cache.set(key, json.dumps({}))

        extracted_registration_fields_protocol = (
            await self._get_extracted_registration_fields(
                conn, test_case, account_protocol
            )
        )
        store.input(extracted_registration_fields_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, AccountProtocol)
            assert result.account
            assert (
                result.account.email
                == extracted_registration_fields_protocol.account_registration_fields.email.lower()
            )
            assert result.account.chat_token is None
            assert result.account.account_state is not None
            assert result.account.chat_user_id is not None

            if test_case != 'update_not_verified_email_with_phone_login':
                # check signup source is `email`
                assert (
                    await conn.fetchval(
                        """
                    select signup_source from account where account_id = $1;
                    """,
                        result.account.account_id,
                    )
                    == 'email'
                )

            if test_case in (
                'user_allowed_to_set_space_booking_type',
                'user_is_not_allowed_to_set_space_booking_type',
            ):
                has_event_permission = await conn.fetchval(
                    """
                    select  (event_permissions ->> 'ALLOWED_TO_SET_SPACE_BOOKING_TYPES')::boolean
                    from    account
                    where   account_id = $1;
                    """,
                    result.account.account_id,
                )
                assert has_event_permission == (
                    test_case == 'user_allowed_to_set_space_booking_type'
                )
            elif test_case in (
                'user_allowed_to_activate_spaces_without_sync',
                'user_is_not_allowed_to_activate_spaces_without_sync',
            ):
                has_event_permission = await conn.fetchval(
                    """
                    select  (event_permissions ->> 'ALLOWED_TO_ACTIVATE_SPACES_WITHOUT_SYNC')::boolean
                    from    account
                    where   account_id = $1;
                    """,
                    result.account.account_id,
                )
                assert has_event_permission == (
                    test_case == 'user_allowed_to_activate_spaces_without_sync'
                )
            elif test_case in (
                'user_allowed_to_cancel_paid_bookings',
                'user_is_not_allowed_to_cancel_paid_bookings',
            ):
                has_event_permission = await conn.fetchval(
                    """
                    select  (event_permissions ->> 'ALLOWED_TO_CANCEL_PAID_BOOKINGS_AS_VENDOR')::boolean
                    from    account
                    where   account_id = $1;
                    """,
                    result.account.account_id,
                )
                assert has_event_permission == (
                    test_case == 'user_allowed_to_cancel_paid_bookings'
                )


@pytest.mark.asyncio
class TestAuthToken:
    @staticmethod
    async def _get_extracted_login_protocol(conn, test_case, account_protocol):
        login = (
            account_protocol.account.email
            if test_case
            in (
                'auth_with_email',
                'already_has_cached_results',
                'auth_with_empty_last_name',
            )
            else 'invalid@asq.global'
        )

        if test_case == 'auth_with_phone':
            login = await conn.fetchval(
                """
                update  account a
                set     phone = '+380500000000'
                where   a.account_id = $1
                returning a.phone;
                """,
                account_protocol.account.account_id,
            )
        elif test_case == 'wrong_phone':
            login = '+380500000000'

        return ExtractedLoginProtocol(login=login)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('auth_with_email', not_raises(Exception)),
            ('auth_with_phone', not_raises(Exception)),
            ('auth_with_empty_last_name', not_raises(Exception)),
            ('already_has_cached_results', not_raises(Exception)),
            (
                'already_has_cached_results_too_many_requests',
                pytest.raises(TooManyRequestsError),
            ),
            ('wrong_email', pytest.raises(NotFoundError)),
            ('wrong_phone', pytest.raises(NotFoundError)),
        ],
    )
    async def test_auth_token(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        cache = mocked_aiohttp_request.app['redis']
        store = AuthToken(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_login_protocol = await self._get_extracted_login_protocol(
            conn, test_case, account_protocol
        )
        login = extracted_login_protocol.login
        request_for_auth_token_key = f'request_for_auth_token:{login}'
        store.input(extracted_login_protocol)
        assert store.is_active()

        if test_case in (
            'already_has_cached_results',
            'already_has_cached_results_too_many_requests',
        ):
            now = (
                time.time() - 100000
                if test_case == 'already_has_cached_results'
                else time.time()
            )
            request_for_auth = {
                'token': 'token',
                'login': login,
                'is_email': True,
                'account_id': account_protocol.account.account_id,
                'user_name': account_protocol.account.first_name,
                'locale': account_protocol.account.locale,
                'last_send': now,
                'send_timest': now,
            }
            await cache.set(
                request_for_auth_token_key,
                json.dumps(request_for_auth),
            )

        if test_case == 'auth_with_empty_last_name':
            await conn.execute(
                """
                update  account a
                set     last_name = null
                where   a.account_id = $1;
                """,
                account_protocol.account.account_id,
            )

        with expected_error:
            result = await store.output()
            assert isinstance(result, AuthTokenProtocol)
            assert result.data_for_auth.get('login') == login


@pytest.mark.asyncio
class TestResentVerification:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('resend_to_email', not_raises(Exception)),
            ('resend_to_phone', not_raises(Exception)),
            ('account_in_request', not_raises(Exception)),
            ('not_logged_in', pytest.raises(RequestDataError)),
            ('invalid_account_id', pytest.raises(NotFoundError)),
        ],
    )
    async def test_resent_verification(
        self,
        db_protocol_rollback,  # pytest fixture
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest_fixture
        test_case,
        expected_error,
    ):
        if test_case == 'account_in_request':
            mocked_aiohttp_request['account'] = account_protocol.account

        verification_method_map = {
            'resend_to_email': 'email',
            'resend_to_phone': 'phone',
            'account_in_request': 'phone',
            'not_logged_in': 'email',
            'invalid_account_id': 'email',
        }

        cache = mocked_aiohttp_request.app['redis']

        store = ResentVerification(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        verification_login_map = {
            'resend_to_email': ACCOUNT_REGISTRATION_FIELDS.get('email'),
            'resend_to_phone': ACCOUNT_REGISTRATION_FIELDS['phone'][
                'formatted_number'
            ],
            'account_in_request': ACCOUNT_REGISTRATION_FIELDS['phone'][
                'formatted_number'
            ],
            'not_logged_in': ACCOUNT_REGISTRATION_FIELDS.get('email'),
            'invalid_account_id': 'unknown@asq.global',
        }
        key = f'verification_request:{verification_method_map[test_case]}:{verification_login_map[test_case]}'
        await cache.set(key, json.dumps({}))

        account_id_map = {
            'resend_to_email': account_protocol.account.account_id,
            'resend_to_phone': account_protocol.account.account_id,
            'account_in_request': None,
            'not_logged_in': None,
            'invalid_account_id': 999999,
        }
        extracted_account_id_protocol = ExtractedAccountIdProtocol(
            account_id=account_id_map[test_case]
        )
        store.input(extracted_account_id_protocol)
        assert not store.is_active()

        extracted_verification_method_protocol = (
            ExtractedVerificationMethodProtocol(
                method=verification_method_map[test_case]
            )
        )
        store.input(extracted_verification_method_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, ResentVerificationProtocol)
            assert result.is_verification_resent
