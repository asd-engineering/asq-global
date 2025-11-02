"""
backend.tests.base.test_annotated_validators
"""

import uuid
from datetime import datetime
from typing import Optional

import pytest
import pytz
from pydantic import BaseModel, ValidationError

from backend.apps.base.validators.annotated_validators import (
    AnyUrlToStr,
    IntToStr,
    SanitizedStr,
    ToLowerCaseStr,
    ToValidIBAN,
    ToValidPhone,
    UnixToDatetime,
    DatetimeToUnix,
    DatetimeToStr,
    StrToDatetime,
    UUIDToStr,
    ToTitleStr,
)
from backend.main import settings
from backend.tests.conftest import not_raises
from backend.tests.organisation_bank import IBAN, INVALID_IBAN
from backend.utils.exceptions import RequestDataError


@pytest.mark.asyncio
class TestAnnotatedValidators:
    @pytest.mark.parametrize(
        'value,expected_error',
        [
            # AnyUrl to str
            ('https://dev.asq.global/', not_raises(Exception)),
            # Not a valid URL
            ('test', pytest.raises(ValidationError)),
            # Not a string
            (1, pytest.raises(ValidationError)),
        ],
    )
    async def test_any_url_to_str(
        self,
        value,
        expected_error,
    ):
        class Model(BaseModel):
            foo: AnyUrlToStr
            bar: Optional[AnyUrlToStr]

        with expected_error:
            m = Model(foo=value, bar=value)
            assert isinstance(m.foo, str)
            assert isinstance(m.bar, str)
            assert m.foo == m.bar == value

    @pytest.mark.parametrize(
        'value,expected_error',
        [
            # int to str
            (1, not_raises(Exception)),
            # str to str
            ('test', not_raises(Exception)),
            # Not a str ot int
            ({}, pytest.raises(ValidationError)),
        ],
    )
    async def test_int_to_str(
        self,
        value,
        expected_error,
    ):
        class Model(BaseModel):
            foo: IntToStr
            bar: Optional[IntToStr]

        with expected_error:
            m = Model(foo=value, bar=value)
            assert isinstance(m.foo, str)
            assert isinstance(m.bar, str)
            assert m.foo == m.bar == str(value)

    @pytest.mark.parametrize(
        'value,expected_error',
        [
            # UUID to str
            (uuid.uuid4(), not_raises(Exception)),
            # str to str
            ('test', not_raises(Exception)),
            # Not a str ot UUID
            (1, pytest.raises(ValidationError)),
        ],
    )
    async def test_uuid_to_str(
        self,
        value,
        expected_error,
    ):
        class Model(BaseModel):
            foo: UUIDToStr

        with expected_error:
            m = Model(foo=value)
            assert isinstance(m.foo, str)
            assert m.foo == str(value)

    @pytest.mark.parametrize(
        'value,expected_error',
        [
            # valid str
            ('test', not_raises(Exception)),
            # str with code injection
            ('<script>alert()</script>', pytest.raises(ValidationError)),
            # Not a str
            (1, pytest.raises(ValidationError)),
        ],
    )
    async def test_satinized_str(
        self,
        value,
        expected_error,
    ):
        class Model(BaseModel):
            foo: SanitizedStr
            bar: Optional[SanitizedStr]

        with expected_error:
            m = Model(foo=value, bar=value)
            assert isinstance(m.foo, str)
            assert isinstance(m.bar, str)
            assert m.foo == m.bar == str(value)

    @pytest.mark.parametrize(
        'value,expected_error',
        [
            ('Test', not_raises(Exception)),
            ('test', not_raises(Exception)),
            # Not a str
            (1, pytest.raises(ValidationError)),
        ],
    )
    async def test_to_lowercase_str(
        self,
        value,
        expected_error,
    ):
        class Model(BaseModel):
            foo: ToLowerCaseStr[str]
            bar: Optional[ToLowerCaseStr[str]]

        with expected_error:
            m = Model(foo=value, bar=value)
            assert isinstance(m.foo, str)
            assert isinstance(m.bar, str)
            assert m.foo == m.bar == value.lower()

    @staticmethod
    def add_whitespaces(value: str) -> str:
        """
        Add whitespaces to the string
        """

        for _ in value:
            value = f'{value} '
        return value

    @pytest.mark.parametrize(
        'value,expected_error',
        [
            (IBAN, not_raises(Exception)),
            # Can strip whitespace
            (f' {IBAN}', not_raises(Exception)),
            (add_whitespaces(IBAN), not_raises(Exception)),
            # Not a str
            (1, pytest.raises(RequestDataError)),
            # Invalid IBAN
            (INVALID_IBAN, pytest.raises(RequestDataError)),
            # Missing IBAN
            (None, pytest.raises(RequestDataError)),
        ],
    )
    async def test_to_valid_iban(
        self,
        value,
        expected_error,
    ):
        class Model(BaseModel):
            foo: ToValidIBAN
            bar: Optional[ToValidIBAN] = None

        with expected_error:
            m = Model(foo=value)
            assert isinstance(m.foo, str)
            assert m.foo == IBAN
            assert not m.bar

    @pytest.mark.parametrize(
        'value,expected_result,expected_error',
        [
            # Valid landline number as str
            ('020 244 2915', '+31202442915', not_raises(Exception)),
            # Valid mobile number as str
            ('+380500000000', '+380500000000', not_raises(Exception)),
            # Valid landline number
            (
                {
                    'formatted_number': '020 244 2915',
                    'region_code': 'NL',
                },
                '+31202442915',
                not_raises(Exception),
            ),
            # Valid mobile number
            (
                {
                    'formatted_number': '+380500000000',
                    'region_code': 'UA',
                },
                '+380500000000',
                not_raises(Exception),
            ),
            # Invalid region code
            (
                {
                    'formatted_number': '+380500000000',
                    'region_code': 'XX',
                },
                None,
                pytest.raises(ValidationError),
            ),
            # Landline number is not allowed for login
            (
                {
                    'formatted_number': '020 244 2915',
                    'region_code': 'NL',
                    'phone_usage_type': 'LOGIN',
                },
                None,
                pytest.raises(ValidationError),
            ),
            # Invalid phone formatting
            (
                {
                    'formatted_number': '+ab02ced087',
                    'region_code': 'NL',
                },
                None,
                pytest.raises(ValidationError),
            ),
            # Invalid phone number
            (
                {
                    'formatted_number': '+63806087978374',
                    'region_code': 'NL',
                },
                None,
                pytest.raises(ValidationError),
            ),
            # Empty phone number
            (
                {
                    'formatted_number': '',
                    'region_code': 'NL',
                },
                None,
                pytest.raises(ValidationError),
            ),
            # Empty field
            (None, None, pytest.raises(ValidationError)),
        ],
    )
    async def test_to_valid_phone(
        self,
        value,
        expected_result,
        expected_error,
    ):
        class Model(BaseModel):
            foo: ToValidPhone

        with expected_error:
            m = Model(foo=value)
            assert isinstance(m.foo, str)
            assert m.foo == expected_result

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                'can_convert_unix_int_timestamp_to_datetime',
                not_raises(Exception),
            ),
            (
                'can_convert_unix_float_timestamp_to_datetime',
                not_raises(Exception),
            ),
            ('not_unix_timestamp', pytest.raises(ValidationError)),
            ('no_unix_timestamp', pytest.raises(ValidationError)),
        ],
    )
    async def test_unix_to_datetime(
        self,
        test_case,
        expected_error,
    ):
        class Model(BaseModel):
            foo: UnixToDatetime

        value = None
        if test_case == 'can_convert_unix_int_timestamp_to_datetime':
            value = int(datetime.now().timestamp())
        elif test_case == 'can_convert_unix_float_timestamp_to_datetime':
            value = datetime.now().timestamp()
        elif test_case == 'not_unix_timestamp':
            value = 'test'

        with expected_error:
            m = Model(foo=value)
            assert isinstance(m.foo, datetime)
            assert m.foo.tzinfo == pytz.UTC

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                'can_convert_datetime_to_unix_timestamp',
                not_raises(Exception),
            ),
            (
                'can_skip_int_to_unix_timestamp_conversion',
                not_raises(Exception),
            ),
            (
                'can_convert_date_string_to_unix_timestamp',
                not_raises(Exception),
            ),
            ('not_valid_string_or_datetime', pytest.raises(ValidationError)),
            ('no_value', pytest.raises(ValidationError)),
        ],
    )
    async def test_datetime_to_unix(
        self,
        test_case,
        expected_error,
    ):
        class Model(BaseModel):
            foo: DatetimeToUnix

        value = None
        now = datetime.now().replace(microsecond=0)
        if test_case == 'can_convert_datetime_to_unix_timestamp':
            value = now
        elif test_case == 'can_convert_date_string_to_unix_timestamp':
            value = f'{now:%Y-%m-%d %H:%M:%S}'
        elif test_case == 'not_valid_string_or_datetime':
            value = 'test'
        elif test_case == 'can_skip_int_to_unix_timestamp_conversion':
            value = int(now.replace(tzinfo=pytz.UTC).timestamp())

        with expected_error:
            m = Model(foo=value)
            assert isinstance(m.foo, int)
            assert m.foo == int(now.replace(tzinfo=pytz.UTC).timestamp())

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                'can_convert_datetime_to_date_string',
                not_raises(Exception),
            ),
            (
                'can_convert_date_string_to_date_string',
                not_raises(Exception),
            ),
            ('not_valid_string_or_datetime', pytest.raises(ValidationError)),
            ('no_value', pytest.raises(ValidationError)),
        ],
    )
    async def test_datetime_to_str(
        self,
        test_case,
        expected_error,
    ):
        class Model(BaseModel):
            foo: DatetimeToStr

        value = None
        now = datetime.now().astimezone(
            tz=pytz.timezone(settings.DEFAULT_TIMEZONE)
        )
        if test_case == 'can_convert_datetime_to_date_string':
            value = now
        elif test_case == 'can_convert_date_string_to_date_string':
            value = f'{now:%Y-%m-%d %H:%M:%S}'
        elif test_case == 'not_valid_string_or_datetime':
            value = 'test'

        with expected_error:
            m = Model(foo=value)
            assert isinstance(m.foo, str)
            assert m.foo == f'{now:%d %b %Y, %H:%M}'

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                'can_convert_datetime_string_to_datetime',
                not_raises(Exception),
            ),
            (
                'can_convert_date_string_to_datetime',
                not_raises(Exception),
            ),
            ('not_valid_string_format', pytest.raises(ValidationError)),
            ('not_date_string', pytest.raises(ValidationError)),
            ('not_string', pytest.raises(ValidationError)),
            ('no_value', pytest.raises(ValidationError)),
        ],
    )
    async def test_str_to_datetime(
        self,
        test_case,
        expected_error,
    ):
        class Model(BaseModel):
            foo: StrToDatetime

        value = None
        now = datetime.now()
        if test_case == 'can_convert_datetime_string_to_datetime':
            value = f'{now:%Y-%m-%d %H:%M}'
        elif test_case == 'can_convert_date_string_to_datetime':
            value = f'{now:%d-%m-%Y}'
        elif test_case == 'not_valid_string_format':
            value = f'{now:%Y-%m-%d %H}'
        elif test_case == 'not_date_string':
            value = 'test'
        elif test_case == 'not_string':
            value = 1

        with expected_error:
            m = Model(foo=value)
            assert isinstance(m.foo, datetime)

            if test_case != 'can_convert_date_string_to_datetime':
                assert f'{m.foo:%Y-%m-%d %H:%M}' == f'{now:%Y-%m-%d %H:%M}'
            else:
                assert f'{m.foo:%d-%m-%Y}' == f'{now:%d-%m-%Y}'

    @pytest.mark.parametrize(
        'value,expected_error',
        [
            ('Test value', not_raises(Exception)),
            ('test value', not_raises(Exception)),
            # Not a str
            (1, pytest.raises(ValidationError)),
        ],
    )
    async def test_to_title_str(
        self,
        value,
        expected_error,
    ):
        class Model(BaseModel):
            foo: ToTitleStr[str]
            bar: ToTitleStr[SanitizedStr]

        with expected_error:
            m = Model(foo=value, bar=value)
            assert isinstance(m.foo, str)
            assert isinstance(m.bar, str)
            assert m.foo == m.bar == value.title()
