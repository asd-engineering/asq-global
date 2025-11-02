"""
backend.apps.account.validators.valid_account_update_fields
"""

from typing import Any, Dict

from buildpg import funcs
from pydantic import ValidationError

from backend.apps.account.extractors.protocols import (
    ExtractedAccountUpdateFieldsProtocol,
)
from backend.apps.account.validators.models import AccountUpdateModel
from backend.apps.account.validators.protocols import (
    ValidAccountUpdateFieldsProtocol,
)
from backend.apps.phone.models import PhoneInput
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ValidAccountUpdateFields(Flowable, SQLReadingMixin):
    """
    ExtractedAccountUpdateFieldsProtocol |
    DBConnectedProtocol -> ( ValidAccountUpdateFields ) ->
        ValidAccountUpdateFieldsProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/unique_account_fields.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_fields_protocol: ExtractedAccountUpdateFieldsProtocol

    async def output(self) -> ValidAccountUpdateFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        email = (
            self._extracted_account_fields_protocol.account_update_fields.get(
                'email'
            )
        )
        phone = (
            self._extracted_account_fields_protocol.account_update_fields.get(
                'phone'
            )
        )

        if email or phone:
            try:
                if phone is not None:
                    phone = PhoneInput(phone=phone).phone
            except ValidationError as exc:
                raise exceptions.JsonBadRequest(
                    error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                    entity=self.__class__.__name__,
                    error_key='phone.not_valid',
                    error_text=str(exc),
                    error_meta={'phone': phone},
                ) from exc

            sql_values = self._prepare_sql_values(email=email, phone=phone)

            try:
                record = await self.run_query('fetchrow_b', **sql_values)
            except Exception as exc:
                raise exceptions.RecordReadingError(
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc
            else:
                if record is not None:
                    error_entity = 'account'
                    error_key, meta_value = None, None

                    if record.get('phone') == phone:
                        error_entity = 'phone'
                        error_key = 'phone.exists'
                        meta_value = phone

                    if record.get('email') == email:
                        error_entity = 'email'
                        error_key = 'email.exists'
                        meta_value = email

                    raise exceptions.JsonBadRequest(
                        error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                        entity=error_entity,
                        error_key=error_key,
                        error_meta={error_entity: meta_value}
                        if meta_value
                        else {},
                    )
        return ValidAccountUpdateFieldsProtocol(
            account_update_fields=AccountUpdateModel(
                **self._extracted_account_fields_protocol.account_update_fields
            )
        )

    @staticmethod
    def _prepare_sql_values(email: str, phone: Any) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        email = funcs.cast(email, 'varchar')
        phone = funcs.cast(phone, 'varchar')

        return {
            'email': email,
            'phone': phone,
        }
