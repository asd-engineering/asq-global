"""
backend.apps.account.stores.updated_account
"""

import uuid
from typing import Any, Dict

from buildpg import Values, funcs

from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.account.validators.protocols import (
    ValidAccountUpdateFieldsProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedAccount(Flowable, SQLReadingMixin, AccountMixin):
    """
    DBConnectedProtocol |
    ValidAccountUpdateFieldsProtocol |
    AccountProtocol -> (
        UpdatedAccount
    ) -> AccountProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/update_account.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _specific_account: AccountProtocol
    _valid_update_fields: ValidAccountUpdateFieldsProtocol

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            record = await self.run_query('fetchrow_b', **sql_values)
            account_as_dict = dict(record)
        except Exception as exc:
            error_entity = 'account'
            error_key = None
            if (
                self._valid_update_fields.account_update_fields.email
                is not None
            ):
                error_entity = 'email'
                error_key = 'email.update_error'
            if (
                self._valid_update_fields.account_update_fields.phone
                is not None
            ):
                error_entity = 'phone'
                error_key = 'phone.update_error'
            raise exceptions.RecordUpdatingError(
                error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                entity=error_entity,
                error_key=error_key,
                error_text=str(exc),
                error_meta={
                    'account_id': self._specific_account.account.account_id,
                    'fields': self._valid_update_fields.account_update_fields,
                },
            ) from exc
        else:
            cache = self._request.app['redis']
            if (
                self._valid_update_fields.account_update_fields.email
                is not None
            ):
                token = uuid.uuid4().hex
                account_as_dict['token'] = token

                await self.run_and_cache(
                    cache,
                    self.verification_cache_key(
                        'email',
                        self._valid_update_fields.account_update_fields.email,
                    ),
                    self.send_email_verification,
                    account=account_as_dict,
                    token=token,
                    email=self._valid_update_fields.account_update_fields.email,
                    request=self._request,
                )

            if (
                self._valid_update_fields.account_update_fields.phone
                is not None
            ):
                token = uuid.uuid4().hex
                account_as_dict['token'] = token
                code = await self.generate_and_cache_phone_code(
                    cache,
                    phone=self._valid_update_fields.account_update_fields.phone,
                    account=account_as_dict,
                )

                await self.run_and_cache(
                    cache,
                    self.verification_cache_key(
                        'phone',
                        self._valid_update_fields.account_update_fields.phone,
                    ),
                    self.send_phone_verification,
                    token=token,
                    account=account_as_dict,
                    code=code,
                    phone=self._valid_update_fields.account_update_fields.phone,
                    request=self._request,
                )

            return AccountProtocol(account=AccountModel(**account_as_dict))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(
            self._specific_account.account.account_id, 'int'
        )
        values = Values(
            first_name=funcs.cast(
                self._valid_update_fields.account_update_fields.first_name,
                'varchar',
            ),
            last_name=funcs.cast(
                self._valid_update_fields.account_update_fields.last_name,
                'varchar',
            ),
            locale=funcs.cast(
                self._valid_update_fields.account_update_fields.locale,
                'varchar',
            ),
            email_verified=funcs.cast(
                False
                if self._valid_update_fields.account_update_fields.email
                else None,
                'boolean',
            ),
            is_pending_update=funcs.cast(
                True
                if any(
                    [
                        self._valid_update_fields.account_update_fields.email,
                        self._valid_update_fields.account_update_fields.phone,
                    ]
                )
                else None,
                'boolean',
            ),
            phone_verified=funcs.cast(
                False
                if self._valid_update_fields.account_update_fields.phone
                else None,
                'boolean',
            ),
            account_state=funcs.cast(
                self._valid_update_fields.account_update_fields.account_state,
                'accountstates',
            ),
            is_subscribed=funcs.cast(
                self._valid_update_fields.account_update_fields.is_subscribed,
                'boolean',
            ),
            last_seen=funcs.cast(None, 'boolean'),
            trigger_updated_at=funcs.cast(True, 'boolean'),
        )

        return {
            'account_id': account_id,
            'values': values,
        }
