"""
backend.apps.base.validators.annotated_validators
"""

import uuid
from datetime import datetime
from typing import Annotated, Union, TypeVar, Dict

import dateutil.parser as parser
import phonenumbers
import pytz
from phonenumbers import NumberParseException
from pydantic import BeforeValidator, AfterValidator, HttpUrl

from backend.apps.account.types import PhoneUsageType
from backend.apps.phone.validators.models import (
    PhoneNumberRequest,
    phone_error_types,
)
from backend.utils import exceptions
from backend.utils.string_sanitizer import StringSanitizer


T = TypeVar('T')


def int_to_str(v: Union[str, int]) -> str:
    """
    Convert input (str or int) to str
    """

    if isinstance(v, int):
        return str(v)

    if isinstance(v, str):
        return v

    raise ValueError(f'Unsupported type: {type(v)}')


def uuid_to_str(v: Union[uuid.UUID, str]) -> str:
    """
    Convert input (UUID or str) to str
    """

    if isinstance(v, uuid.UUID):
        return str(v)

    if isinstance(v, str):
        return v

    raise ValueError(f'Unsupported type: {type(v)}')


def any_url_to_str(v: HttpUrl) -> str:
    """
    Convert pydantic HttpUrl to str
    """

    return str(v)


def sanitize_string(value: str) -> str:
    """
    Sanitize string using html_sanitizer package. Raise ValueError if code injection detected
    """

    if not isinstance(value, str):
        raise ValueError('String required')

    sanitized = StringSanitizer().sanitize(value)
    if value != sanitized:
        raise ValueError('code_injection')

    return value


def str_to_lower(value: str) -> str:
    """
    Convert string to lower case
    """

    try:
        return value.lower()
    except Exception as exc:
        raise ValueError(f'Failed to convert to lower case: {exc}') from exc


def str_to_title(value: str) -> str:
    """
    Convert string to title string
    """

    try:
        return value.title()
    except Exception as exc:
        raise ValueError(f'Failed to convert to title: {exc}') from exc


def validate_phone_number(phone_number: Union[Dict[str, str], str]) -> str:
    """
    Validate phone number
    """

    if not phone_number:
        raise ValueError('Validation failed: Phone number empty')

    if isinstance(phone_number, str):
        phone_number = {'formatted_number': phone_number, 'region_code': 'NL'}

    validated_phone_req = PhoneNumberRequest.model_validate(phone_number)
    phone_number = validated_phone_req.formatted_number
    phone_region = validated_phone_req.region_code
    phone_usage_type = validated_phone_req.phone_usage_type

    try:
        p = phonenumbers.parse(phone_number, phone_region)
        v = phonenumbers.is_valid_number(p)

        if v is False:
            raise ValueError(f'Validation failed: {phone_error_types[5]}')

        if phone_usage_type is PhoneUsageType.LOGIN:
            t = phonenumbers.number_type(p)

            if t is not phonenumbers.PhoneNumberType.MOBILE:
                raise ValueError(
                    f'This is not a mobile number and thus cannot receive SMS for login: {phone_error_types[6]}',
                )

        return phonenumbers.format_number(
            p, phonenumbers.PhoneNumberFormat.E164
        )
    # fail completely (with a NumberParseException) on inputs that cannot be uniquely parsed
    # or that can't possibly be phone numbers.
    except NumberParseException as e:
        error_key = phone_error_types[e.error_type]  # code to key
        raise ValueError(f'{e.args}: {error_key}') from e


def _validate_iban(iban: str, letters: dict) -> int:
    """
    Second part of validation IBAN number,
    Converted the string to an integer (i.e. ignore leading zeroes)
    Calculate mod-97 of the new number, which results in the remainder > 7.
    """

    iban_inverted = f'{iban[4:]}{iban[:4]}'
    iban_numbered = iban_inverted.translate(letters)

    return int(iban_numbered) % 97


def _check_validation_chars_iban(iban: str, letters: dict) -> int:
    """
    First part of validation IBAN number,
    Replaced the two check digits by 00 and
    Moved the four initial characters to the end of the string
    """

    zeros_iban = f'{iban[:2]}00{iban[4:]}'
    iban_inverted = zeros_iban[4:] + zeros_iban[:4]
    iban_numbered = iban_inverted.translate(letters)

    verification_chars = 98 - (int(iban_numbered) % 97)

    if verification_chars < 10:
        verification_chars = '{:02}'.format(int(verification_chars))
    return verification_chars


def _validate_iban_number_format(iban: str) -> bool:
    """
    The preferred algorithm is:

    1. Check that the total IBAN length is correct as per the country.
       If not, the IBAN is invalid.
    2. Replace the two check digits by 00 (e.g. GB00 for the UK)
    3. Move the four initial characters to the end of the string
    4. Replace the letters in the string with digits, expanding the string as necessary,
       such that A or a = 10, B or b = 11, and Z or z = 35.
       Each alphabetic character is therefore replaced by 2 digits
    5. Convert the string to an integer (i.e. ignore leading zeroes)
    6. Calculate mod-97 of the new number, which results in the remainder > 7.
       Subtract the remainder from 98, and use the result for the two check digits.
       If the result is a single digit number,
       pad it with a leading 0 to make a two-digit number
    """

    letter_mapper = {
        'A': 10,
        'B': 11,
        'C': 12,
        'D': 13,
        'E': 14,
        'F': 15,
        'G': 16,
        'H': 17,
        'I': 18,
        'J': 19,
        'K': 20,
        'L': 21,
        'M': 22,
        'N': 23,
        'O': 24,
        'P': 25,
        'Q': 26,
        'R': 27,
        'S': 28,
        'T': 29,
        'U': 30,
        'V': 31,
        'W': 32,
        'X': 33,
        'Y': 34,
        'Z': 35,
        '0': 0,
        '1': 1,
        '2': 2,
        '3': 3,
        '4': 4,
        '5': 5,
        '6': 6,
        '7': 7,
        '8': 8,
        '9': 9,
    }

    try:
        letters = {ord(k): str(v) for k, v in letter_mapper.items()}
        if str(_check_validation_chars_iban(iban, letters)) == str(iban[2:4]):
            return _validate_iban(iban, letters) == 1
    except Exception as exc:
        raise exceptions.RequestDataError(
            error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
            entity='iban',
            error_text=str(exc),
        ) from exc


def validate_iban(iban: str) -> str:
    """
    Validate IBAN
    """

    exc = exceptions.RequestDataError(
        error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
        entity='iban',
        error_key='iban.not_valid',
        error_text='IBAN number is not valid',
        error_meta={'iban': iban},
    )

    if not isinstance(iban, str):
        raise exc

    # Validate and return string without whitespace
    iban = iban.replace(' ', '')

    # Validate and return iban.
    if _validate_iban_number_format(iban.upper()):
        return iban.upper()

    raise exc


def unix_to_datetime(value: Union[int, float]) -> datetime:
    """
    Converts UNIX timestamp to datetime object
    """

    try:
        return datetime.fromtimestamp(value, tz=pytz.UTC)
    except Exception as exc:
        raise ValueError(
            f'Failed to convert to datetime: {exc}. UNIX timestamp required'
        ) from exc


def datetime_to_unix(value: Union[datetime, str, int]) -> int:
    """
    Converts datetime object or date strings to UNIX timestamp
    """

    if isinstance(value, int):
        return value

    if isinstance(value, str):
        try:
            value = parser.parse(value)
        except ValueError as exc:
            raise ValueError(
                'Value is not a datetime object or date string'
            ) from exc

    if not isinstance(value, datetime):
        raise ValueError('Datetime object required')

    return int(value.replace(tzinfo=pytz.UTC).timestamp())


def datetime_to_str(value: Union[datetime, str]) -> str:
    """
    Converts datetime object or date string to date string
    """

    if isinstance(value, str):
        try:
            value = parser.parse(value)
        except ValueError as exc:
            raise ValueError(
                'Value is not a datetime object or date string'
            ) from exc

    if not isinstance(value, datetime):
        raise ValueError('Datetime object required')

    return f'{value:%d %b %Y, %H:%M}'


def str_to_datetime(value: str) -> datetime:
    """
    Converts date string to datetime object
    """

    if not isinstance(value, str):
        raise ValueError('String required')

    exception = False

    try:
        return datetime.strptime(value, '%Y-%m-%d %H:%M')
    except Exception:
        exception = True

    try:
        return datetime.strptime(value, '%d-%m-%Y')
    except Exception:
        exception = True

    if exception:
        raise ValueError(
            'Provided string must have a strict format YYYY-MM-DD HH:MM or DD-MM-YYYY'
        )


AnyUrlToStr = Annotated[HttpUrl, AfterValidator(any_url_to_str)]
DatetimeToStr = Annotated[
    Union[datetime, str], AfterValidator(datetime_to_str)
]
DatetimeToUnix = Annotated[
    Union[datetime, str, int], AfterValidator(datetime_to_unix)
]
IntToStr = Annotated[Union[str, int], BeforeValidator(int_to_str)]
SanitizedStr = Annotated[str, BeforeValidator(sanitize_string)]
StrToDatetime = Annotated[str, AfterValidator(str_to_datetime)]
ToLowerCaseStr = Annotated[T, BeforeValidator(str_to_lower)]
ToTitleStr = Annotated[T, BeforeValidator(str_to_title)]
ToValidIBAN = Annotated[str, BeforeValidator(validate_iban)]
ToValidPhone = Annotated[
    Union[str, Dict[str, str]], BeforeValidator(validate_phone_number)
]
UnixToDatetime = Annotated[Union[int, float], AfterValidator(unix_to_datetime)]
UUIDToStr = Annotated[Union[uuid.UUID, str], BeforeValidator(uuid_to_str)]
