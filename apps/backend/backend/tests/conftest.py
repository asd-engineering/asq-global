"""
backend.tests.conftest
"""

import json
import logging
import math
import os
import pathlib
from contextlib import contextmanager
from datetime import datetime
from typing import List, Dict, Any

import asyncio

import deepl
import pytest
import tartiflette
from aioauth_client import FacebookClient
from aiohttp import web
from aiohttp.test_utils import make_mocked_request
from aiojobs import create_scheduler
from buildpg import asyncpg
import fakeredis.aioredis
from imagekitio import ImageKit
from mollie.api.client import Client as MollieClient
from mollie.api.resources.payments import Payments
from pydantic.dataclasses import dataclass
from slack_sdk.web.async_client import AsyncWebClient
from stream_chat import StreamChatAsync

from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.account.stores.updated_account import UpdatedAccount
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.setup_pool import setup_pool
from backend.apps.organisation_bank.stores.specific_organisation_bank_data import (
    SpecificOrganisationBankData,
)
from backend.apps.qc.commands import Commands
from backend.main.routes import setup_routes
from backend.main.settings import get_postgres_url, Config
from backend.server_utils.setup_graphql_engine import collect_engine_modules
from backend.tests.calendar_client_mock import (
    MockedClient,
    DUMMY_CALENDAR_ACCESS_TOKEN,
    DUMMY_CALENDAR_REFRESH_TOKEN,
)
from backend.utils.blacklist import BlacklistState
from backend.utils.exceptions import error_coercer
from backend.utils.graphql_request_context import GraphQLRequestContext
from backend.utils.graphql_subscription_state import GraphQLSubscriptionState
from backend.utils.requests_mocks import MockServer

# TODO Include case with CI/CD env

LOGGER = logging.getLogger(__name__)
ENV_CONFIG = os.getenv('ENV_CONFIG', 'local')
TEST_ENV_CONFIG = 'test'
PROJ_ROOT = pathlib.Path(os.path.abspath(__file__)).parent.parent.parent
CONFIG_FILE_NAME = os.getenv(
    'CONFIG_FILE_NAME', f'{PROJ_ROOT}/config/{ENV_CONFIG}/config.yaml'
)
TEST_CONFIG_FILE_NAME = os.getenv(
    'CONFIG_FILE_NAME', f'{PROJ_ROOT}/config/{TEST_ENV_CONFIG}/config.yaml'
)
if os.path.isfile(CONFIG_FILE_NAME):
    settings = Config(CONFIG_FILE_NAME)

else:
    settings = Config()

if os.path.isfile(TEST_CONFIG_FILE_NAME):
    test_settings = Config(TEST_CONFIG_FILE_NAME)
else:
    test_settings = Config()

PG_URL = get_postgres_url(settings)
PG_URL_TEST = get_postgres_url(test_settings)


# Added this value to the Chainwrapper.
#   If it exists and is True, it will roll back instead of commit.
def pytest_configure():
    pytest.rollback_db = False


async def local_db_engine():
    return await asyncpg.connect_b(PG_URL)


async def setup_test_db():  # sourcery skip: use-contextlib-suppress
    """
    Removing the old test database environment and creating new clean
    environment.
    """

    # test params
    test_db_name = test_settings.DATABASE['database']
    test_db_user = test_settings.DATABASE['user']
    testdb_password = test_settings.DATABASE['password']

    conn = await local_db_engine()

    commands = Commands(
        db_user=test_db_user, db_password=testdb_password, db_name=test_db_name
    )
    commands.wait_test_database_readiness()

    is_db_exist = 1  # Set to zero exit code if db exist
    try:
        is_db_exist = commands.check_if_database_exist()
    except BaseException:
        pass

    if is_db_exist == 0:
        commands.create_test_database()
    else:
        await conn.execute_b(
            f"""
            DO
            $do$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1
                        FROM   pg_catalog.pg_roles
                        WHERE  rolname = '{test_db_user}') THEN
                        CREATE USER {test_db_name} WITH PASSWORD '{testdb_password}';
                    END IF;
                END
            $do$;
            """
        )

        await conn.execute_b(f'ALTER USER {test_db_user} CREATEDB;')
        await conn.execute_b(f'ALTER ROLE {test_db_user} SUPERUSER;')
        await conn.execute_b(
            f'ALTER ROLE {test_db_user} SET search_path TO asq,public,cron;'
        )

    commands.create_test_database_tables_for_pytest()
    commands.populate_test_database_with_mocks()

    await conn.close()


async def teardown_test_db(conn):
    """
    Removing the test database environment.
    """

    test_db_name = test_settings.DATABASE['database']
    test_db_user = test_settings.DATABASE['user']

    await conn.execute_b(f'DROP DATABASE IF EXISTS {test_db_name}')
    await conn.execute_b(f'drop role if exists {test_db_user}')


@pytest.fixture(scope='session')
def event_loop():
    """
    https://github.com/pytest-dev/pytest-asyncio/issues/75
    """
    return asyncio.get_event_loop()


@pytest.fixture(scope='session')
def db():
    """
    The fixture for setting up test database
    """

    loop = asyncio.get_event_loop()
    loop.run_until_complete(setup_test_db())


# Redefined event_loop to be of scope session, so we only create 1 pool instance
@pytest.fixture(scope='session', autouse=True)
async def db_connected_protocol(db):
    # Before a test
    pool = await setup_pool(connection_dns=PG_URL_TEST)
    db_connected = DBConnector(connection=pool)
    protocol = await db_connected.output()

    yield protocol

    await protocol.connection.close()


@pytest.fixture(scope='function')
async def db_protocol_rollback():
    conn = await asyncpg.connect_b(PG_URL_TEST)

    _json_encoder_decoder = {'encoder': json.dumps, 'decoder': json.loads}
    _codecs = {
        'json': _json_encoder_decoder,
        'jsonb': _json_encoder_decoder,
    }

    for _typename, _callable_dict in _codecs.items():
        await conn.set_type_codec(
            _typename,
            encoder=_callable_dict.get('encoder'),
            decoder=_callable_dict.get('decoder'),
            schema='pg_catalog',
        )

    tr = conn.transaction()
    await tr.start()

    db_connected = DBConnector(connection=conn)

    yield await db_connected.output()

    await tr.rollback()
    await conn.close()


@pytest.fixture
async def mock_server():
    server = MockServer()
    yield await server.init()
    await server.stop()


@contextmanager
def not_raises(exception):
    try:
        yield
    except exception:
        raise pytest.fail(f'DID RAISE {exception}') from exception


@pytest.fixture(scope='session')
async def ttftt_engine():
    sdl_dir = os.path.join(PROJ_ROOT, 'backend/apps/')
    modules = collect_engine_modules()
    yield await tartiflette.create_engine(
        sdl=sdl_dir, modules=modules, error_coercer=error_coercer
    )


@pytest.fixture
def ttftt_engine_context(web_app):
    req = make_mocked_request('POST', '/graphql', app=web_app)
    req['account'] = {}
    return GraphQLRequestContext(
        {
            'is_chain_valid': True,
            'app': web_app,
            'req': req,
            'chain': [],
        }
    )


@pytest.fixture
async def redis():
    """
    Mock for Redis.
    """

    async def iscan(match):
        for i in [
            b'invitation_request:1:test@gmail.com',
        ]:
            yield i

    mocked_redis = fakeredis.aioredis.FakeRedis()
    mocked_redis.iscan = iscan

    yield mocked_redis


@pytest.fixture(autouse=True)
def no_real_email_sending(monkeypatch):
    async def _patched_email_verification(*args, **kwargs):
        pass

    monkeypatch.setattr(
        UpdatedAccount,
        'send_email_verification',
        _patched_email_verification,
        raising=True,
    )


@pytest.fixture(autouse=True)
def no_real_sms_sending(monkeypatch):
    async def _patched_sms_verification(*args, **kwargs):
        pass

    monkeypatch.setattr(
        UpdatedAccount,
        'send_phone_verification',
        _patched_sms_verification,
        raising=True,
    )


@pytest.fixture(autouse=True)
def no_iban_verification(monkeypatch):
    async def _patched_iban_data(*args, **kwargs):
        return b'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
        <IBANCheckInterface mode="direct" senderID="S1284" version="1.0" createDateTime="2020-04-03T17:59:00.827Z"
        messageCount="1" type="TransactionResponse">
            <IBANCheckTransactionResponse entranceCode="S128420200403175900798">
                <IBAN>NL59INGB0748545824</IBAN>
                <AssumedName>Zeland</AssumedName>
                <DebtorReference>12345678</DebtorReference>
                <IBANCheckResult>
                    <IBANResult>KNOWN</IBANResult>
                    <NameResult>MATCHING</NameResult>
                    <SuggestedName>Naar Zeeland</SuggestedName>
                    <AccountStatus>ACTIVE</AccountStatus>
                </IBANCheckResult>
                <AccountDetails>
                    <AccountType>ORGANISATION</AccountType>
                    <IsJointAccount>true</IsJointAccount>
                    <NumberOfAccountHolders>2</NumberOfAccountHolders>
                    <CountryName>Netherlands</CountryName>
                </AccountDetails>
            </IBANCheckTransactionResponse>
        </IBANCheckInterface>
        '''

    monkeypatch.setattr(
        SpecificOrganisationBankData,
        'check_iban_data',
        _patched_iban_data,
        raising=True,
    )


@pytest.fixture(autouse=True)
def no_real_mollie_payment_creation(monkeypatch):
    def _patched_mollie_response(*args, **kwargs):
        @dataclass
        class Payment:
            id: str = "tr_7UhSN1zuXS"
            expires_at: str = "2020-03-20T09:28:37+00:00"
            checkout_url: str = (
                "https://www.mollie.com/payscreen/select-method/7UhSN1zuXS"
            )

        return Payment()

    monkeypatch.setattr(
        Payments,
        'create',
        _patched_mollie_response,
        raising=True,
    )
    monkeypatch.setattr(
        Payments,
        'update',
        _patched_mollie_response,
        raising=True,
    )
    return _patched_mollie_response()


@pytest.fixture(autouse=True)
def patched_imagekit_client(monkeypatch):
    def _patched_bulk_delete(cli: ImageKit, file_ids: List[str]):
        if not file_ids:
            raise ValueError('List of images IDs must not be empty')
        return {
            'error': None,
            'response': {
                'successfullyDeletedFileIds': [
                    '5f1578c02f49a711ef8b00b0',
                    '5f1578bf50a7e825025cabda',
                ]
            },
        }

    def _patched_delete(cli: ImageKit, file_id: str):
        if not file_id:
            raise ValueError('File IDs must not be empty')
        return {
            'error': None,
            'response': {
                'successfullyDeletedFileIds': [
                    '5f1578c02f49a711ef8b00b0',
                ]
            },
        }

    class MockedResponseMetadata:
        def __init__(self, url, name, fileId, thumbnailUrl):
            self.url = url
            self.name = name
            self.fileId = fileId
            self.thumbnailUrl = thumbnailUrl

        @property
        def raw(self):
            return {
                'url': self.url,
                'name': self.name,
                'fileId': self.fileId,
                'thumbnailUrl': self.thumbnailUrl,
            }

    class MockedUploadFileResult:
        def __init__(self, url, name, fileId, thumbnailUrl):
            self.url = url
            self.name = name
            self.fileId = fileId
            self.thumbnailUrl = thumbnailUrl

        @property
        def response_metadata(self):
            return MockedResponseMetadata(
                self.url, self.name, self.fileId, self.thumbnailUrl
            )

    def _patched_upload_file(
        cli: ImageKit, file: bytes, file_name: str, options: Dict[Any, str]
    ):
        return MockedUploadFileResult(
            url='https://media.asq.global/examples/venue/1_3STb78KM0.jpg',
            name=file_name,
            fileId='5ea443593329e312344412fa',
            thumbnailUrl='https://media.asq.global/examples/venue/1_3STb78KM0.jpg',
        )

    client = ImageKit(
        private_key="private_fake:",
        public_key="public_fake123:",
        url_endpoint="fake.com",
        options={},
    )

    monkeypatch.setattr(ImageKit, 'bulk_file_delete', _patched_bulk_delete)

    monkeypatch.setattr(ImageKit, 'delete_file', _patched_delete)

    monkeypatch.setattr(ImageKit, 'upload_file', _patched_upload_file)

    return client


@pytest.fixture(autouse=True)
async def mocked_chat_client(monkeypatch):
    def _patched_channel(*args, **kwargs):
        @dataclass
        class Channel:
            @staticmethod
            async def send_message(*args, **kwargs):
                pass

            @staticmethod
            async def create(*args, **kwargs):
                pass

            @staticmethod
            async def show(*args, **kwargs):
                pass

            @staticmethod
            async def add_members(*args, **kwargs):
                return {
                    'member_id': args[0][0],
                    'is_member_added': True,
                }

            @staticmethod
            async def remove_members(*args, **kwargs):
                return {
                    'member_id': args[0][0],
                    'is_member_removed': True,
                }

            @staticmethod
            async def send_event(*args, **kwargs):
                pass

        return Channel()

    async def _patched_upsert(*args, **kwargs):
        return True

    def _patched_token(*args, **kwargs):
        return 'token'

    client = StreamChatAsync(
        api_key='api_key_fake:',
        api_secret='api_secret_fake:',
    )

    monkeypatch.setattr(
        StreamChatAsync, 'upsert_user', _patched_upsert, raising=False
    )
    monkeypatch.setattr(
        StreamChatAsync, 'upsert_users', _patched_upsert, raising=False
    )
    monkeypatch.setattr(
        StreamChatAsync, 'create_token', _patched_token, raising=False
    )
    monkeypatch.setattr(
        StreamChatAsync, 'channel', _patched_channel, raising=False
    )

    yield client

    await client.close()


@pytest.fixture(autouse=True)
async def mocked_deepl_client(monkeypatch):
    def _patched_translation(*args, **kwargs):
        class Translation:
            @property
            def text(self, *args, **kwargs):
                return 'Test'

        return Translation()

    translator = deepl.Translator(auth_key=settings.DEEPL_AUTH_KEY)

    monkeypatch.setattr(
        deepl.Translator, 'translate_text', _patched_translation, raising=False
    )

    yield translator


PAYMENT_ID = 'tr_mOcKeDpAyMeNtId'
REFUND_ID = 'tr_mOcKeDrEFuNdId'
TEST_MOLLIE_API_KEY = 'test_mollie_key'
CHECKOUT_URL = 'https://www.mollie.com/payscreen/select-method/7UhSN1zuXS'


@pytest.fixture(autouse=True)
async def mocked_mollie_client(monkeypatch):
    client: MollieClient = MollieClient()

    class MockedRefund:
        """
        Call: client.payments.get(:payment_id).refunds.create(:refund_body)
        """

        id: str = REFUND_ID

    class MockedRefunds:
        """
        Call: client.payments.get(:payment_id).refunds
        """

        @classmethod
        def create(cls, data: Dict[str, Any]) -> [MockedRefund]:
            return MockedRefund

    class MockedPayment:
        """
        Call: client.payments.get(:payment_id)
        """

        _payment_id: str
        amount: Dict[str, Any] = {
            'value': 100.00,
        }
        amountRefunded: Dict[str, Any] = {
            'value': 100.00,
        }
        metadata: Dict[str, Any] = {
            'booking_id': 1,
            'order_id': 1,
        }
        status: str = 'paid'

        def __init__(self, payment_id: str) -> None:
            if payment_id != PAYMENT_ID:
                raise ValueError

            self._payment_id = payment_id

        def get(self, attribute: str, *args: any, **kwargs: Any) -> Any:
            return getattr(self, attribute)

        @property
        def refunds(self) -> MockedRefunds:
            return MockedRefunds()

        @property
        def checkout_url(self) -> str:
            return CHECKOUT_URL

        @property
        def id(self) -> str:
            return PAYMENT_ID

        @property
        def expires_at(self) -> str:
            return f'{datetime.now():%Y-%m-%dT%H:%M:%S}'

    class MockedPayments:
        @staticmethod
        def get(payment_id) -> MockedPayment:
            return MockedPayment(payment_id)

        @staticmethod
        def update(resource_id: str, data: Dict[str, Any]) -> MockedPayment:
            return MockedPayment(PAYMENT_ID)

        @staticmethod
        def create(parameters: Dict[str, Any]) -> MockedPayment:
            return MockedPayment(PAYMENT_ID)

    monkeypatch.setattr(
        client,
        'payments',
        MockedPayments,
        raising=True,
    )

    yield client


class MockedNats:
    task = None

    def __init__(self, *args, **kwargs):
        pass

    async def start(self):
        return self

    async def drain(self):
        pass

    async def publish(self, task_name, task_payload):
        self.task = task_payload


@pytest.fixture()
async def web_app(db_connected_protocol, redis):
    app = web.Application()
    scheduler = await create_scheduler()
    app['AIOJOBS_SCHEDULER'] = scheduler
    app['pool'] = db_connected_protocol.connection
    app['redis'] = redis
    app['settings'] = settings

    setup_routes(app)

    nats = await MockedNats(app).start()
    app['nats'] = nats

    persistent_conn = await asyncpg.connect_b(PG_URL_TEST)
    app['PERSISTENT_DB_CONNECTION'] = persistent_conn

    yield app

    await nats.drain()
    await scheduler.close()
    await app['PERSISTENT_DB_CONNECTION'].close()


@pytest.fixture()
async def global_subscription_state(web_app):
    state = GraphQLSubscriptionState()
    await state.populate(web_app)

    yield state

    del state


@pytest.fixture()
async def blacklist_state(web_app):
    state = BlacklistState()
    await state.populate(web_app)

    yield state

    del state


@pytest.fixture()
async def mocked_aiohttp_request(web_app):
    """
    Mocked aiohttp request
    """

    request = make_mocked_request('POST', '/', app=web_app)

    nats = await MockedNats(request.app).start()
    request.app['nats'] = nats

    yield request

    await nats.drain()


@pytest.fixture()
async def mocked_socket_manager(mocked_aiohttp_request):
    nats = await MockedNats(mocked_aiohttp_request.app).start()

    yield nats

    await nats.drain()


@pytest.fixture(autouse=True)
def no_real_facebook(monkeypatch):
    async def user_info(*args, **kwargs):
        class User:
            id = 1
            email = 'stas@gmail.com'
            first_name = 'Stanislav'
            last_name = 'Diadechko'

        return User(), {}

    monkeypatch.setattr(
        FacebookClient,
        'user_info',
        user_info,
        raising=True,
    )


@pytest.fixture
async def pending_order_record(db_connected_protocol):
    order_record = await db_connected_protocol.connection.fetchrow(
        '''
        select  o.*
        from    "order" o
        join    order_item oi on oi.order_id = o.order_id
        join    booking b on o.booking_id = b.booking_id
        where   o.order_status = 'PENDING'
        and     o.total_paid = 0.0
        limit   1;
        '''
    )
    assert order_record
    yield dict(order_record)


@pytest.fixture
async def get_vendor(db_protocol_rollback):
    """
    Fetch random vendor record
    """

    conn = db_protocol_rollback.connection

    vendor = await conn.fetchrow(
        """
        select  a.*, r.role_type, o.organisation_id
        from    account a
        join    account_organisation_role aor on a.account_id = aor.account_id
        join    "role" r on aor.role_id = r.role_id
        join    organisation o on aor.organisation_id = o.organisation_id
        join    venue v on o.organisation_id = v.organisation_id
        join    "space" s on v.venue_id = s.venue_id
        where   r.role_type = 'OWNER'::roletype and s.is_active = true
        order by random()
        limit   1;
        """
    )
    assert vendor
    yield AccountModel(**vendor)


@pytest.fixture
async def account_protocol(db_connected_protocol):
    async with db_connected_protocol.connection.acquire() as conn:
        account = await conn.fetchrow(
            """
            select  a.*, null as role_type, null as organisation_id, i.image_url as avatar_image
            from    account a
            join    image i on i.entity_type = 'ACCOUNT'::imageentitytypes and i.entity_id = a.account_id
            order   by random()
            limit   1;
            """
        )
        assert account
        account = AccountModel(**account)
    yield AccountProtocol(account=account)


async def truncate_table(conn, table_name, is_cascade=False):
    if is_cascade:
        await conn.execute(f"""truncate {table_name} cascade;""")
    else:
        await conn.execute(f"""truncate only {table_name};""")


def round_value(n, decimals=0):
    expo_n = n * 10**decimals
    if abs(expo_n) - abs(math.floor(expo_n)) < 0.5:
        return math.floor(expo_n) / 10**decimals
    return math.ceil(expo_n) / 10**decimals


@pytest.fixture(autouse=True)
async def mocked_calendar_client(monkeypatch):
    yield MockedClient(
        client_id=settings.CRONOFY_CLIENT_ID,
        client_secret=settings.CRONOFY_CLIENT_SECRET,
        data_center=settings.CRONOFY_DATA_CENTER or 'de',
        access_token=DUMMY_CALENDAR_ACCESS_TOKEN,
        refresh_token=DUMMY_CALENDAR_REFRESH_TOKEN,
        token_expiration=datetime.now(),
    )


@pytest.fixture
async def corrupted_calendar_client(monkeypatch):
    yield MockedClient(
        client_id=settings.CRONOFY_CLIENT_ID,
        client_secret=settings.CRONOFY_CLIENT_SECRET,
        data_center=settings.CRONOFY_DATA_CENTER or 'de',
        access_token=DUMMY_CALENDAR_ACCESS_TOKEN,
        refresh_token=DUMMY_CALENDAR_REFRESH_TOKEN,
        token_expiration=datetime.now(),
        raise_errors=True,
    )


@pytest.fixture(autouse=True)
async def mocked_slack_client(monkeypatch):
    async def _patched_post_message(*args, **kwargs):
        return kwargs

    client = AsyncWebClient(token=settings.SLACK_SDK_OAUTH_TOKEN)

    monkeypatch.setattr(
        AsyncWebClient,
        'chat_postMessage',
        _patched_post_message,
        raising=False,
    )

    yield client


class MockResponse:
    def __init__(self, _json, status, headers=None):
        self._json = _json
        self.status = status
        self.headers = headers

    async def json(self):
        return json.loads(self._json)

    async def __aexit__(self, exc_type, exc, tb):
        pass

    async def __aenter__(self):
        return self
