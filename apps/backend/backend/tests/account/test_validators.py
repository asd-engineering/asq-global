"""
backend.tests.account.test_validators
"""

import pytest

from backend.apps.account.extractors.protocols import (
    ExtractedAccountUpdateFieldsProtocol,
    ExtractedAccountRegistrationFieldsProtocol,
)
from backend.apps.account.types import UserRoleStates
from backend.apps.account.validators.models import (
    RegistrationInputModel,
)
from backend.apps.account.validators.protocols import (
    ValidAccountUpdateFieldsProtocol,
)
from backend.apps.account.validators.valid_account_update_fields import (
    ValidAccountUpdateFields,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest


@pytest.mark.asyncio
class TestValidAccountUpdateFields:
    @pytest.fixture
    def extracted_account_registr_fields(self):
        return ExtractedAccountRegistrationFieldsProtocol(
            account_registration_fields=RegistrationInputModel.model_validate(
                {
                    'email': '1234@asq.global',
                    'first_name': 'tester',
                    'last_name': 'test',
                    'phone': {
                        'formatted_number': '+31638060874',
                        'region_code': 'NL',
                    },
                    'is_subscribed': False,
                }
            )
        )

    @pytest.fixture
    def invalid_extracted_account_registr_fields(self):
        invalid_email_in_body = {
            'email': 'wfdsfsdfsdf',
        }
        return ExtractedAccountRegistrationFieldsProtocol(
            account_registration_fields=RegistrationInputModel.model_validate(
                invalid_email_in_body
            )
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_email', not_raises(Exception)),
            ('valid_phone', not_raises(Exception)),
            ('no_email_or_phone', not_raises(Exception)),
            ('existing_email', pytest.raises(JsonBadRequest)),
            ('invalid_phone', pytest.raises(JsonBadRequest)),
            ('existing_phone', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_valid_account_update_fields(
        self, test_case, expected_error, db_protocol_rollback, account_protocol
    ):
        conn = db_protocol_rollback.connection
        update_fields = {
            'email': 'new@asq.global',
            'first_name': 'tester',
            'last_name': 'test',
            'locale': 'NL',
            'phone': '+380500000000',
            'account_state': UserRoleStates.BOOKER.value,
            'is_subscribed': False,
        }

        if test_case == 'valid_email':
            update_fields['phone'] = None
        elif test_case == 'valid_phone':
            update_fields['email'] = None
        elif test_case == 'existing_email':
            update_fields['email'] = account_protocol.account.email
            update_fields['phone'] = None
        elif test_case == 'no_email_or_phone':
            update_fields['email'] = None
            update_fields['phone'] = None
        elif test_case == 'invalid_phone':
            update_fields['phone'] = '3545454'
        elif test_case == 'existing_phone':
            update_fields['phone'] = await conn.fetchval(
                """
                update  account a
                set     phone = '+380500000001'
                where   a.account_id = (select account_id from account where a.account_id != $1 limit 1)
                returning a.phone;
                """,
                account_protocol.account.account_id,
            )

        validator = ValidAccountUpdateFields()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        extracted_fields_protocol = ExtractedAccountUpdateFieldsProtocol(
            account_update_fields=update_fields
        )
        validator.input(extracted_fields_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, ValidAccountUpdateFieldsProtocol)
            assert (
                result.account_update_fields.account_state
                == update_fields['account_state']
            )

            if test_case == 'valid_phone':
                assert (
                    result.account_update_fields.phone
                    == update_fields['phone']
                )
            else:
                assert not result.account_update_fields.phone

            assert result.account_update_fields.email == update_fields['email']
            assert (
                result.account_update_fields.first_name
                == update_fields['first_name']
            )
