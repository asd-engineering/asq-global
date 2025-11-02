"""
backend.apps.account.stores.created_account
"""

import uuid
from typing import Any, Dict

from aiojobs.aiohttp import spawn
from asyncpg import UniqueViolationError
from buildpg import funcs

from backend.apps.account.extractors.protocols import (
    ExtractedAccountRegistrationFieldsProtocol,
)
from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.models import LocaleType
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.account.types import UserRoleStates, UserEventPermissionType
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.main.settings import settings
from backend.reflow import Flowable
from backend.utils import exceptions
from backend.utils.misc import normalize_phone


class CreatedAccount(Flowable, SQLReadingMixin, AccountMixin):
    """
    DBConnectedProtocol |
    ExtractedAccountRegistrationFieldsProtocol -> (
        CreatedAccount
    ) -> AccountProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/registered_account.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_registration_fields: ExtractedAccountRegistrationFieldsProtocol

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            account = await self.run_query('fetchrow_b', **sql_values)
        except UniqueViolationError as exc:
            exc_dict = exc.as_dict()
            error_entity = 'account'
            error_key, meta_value = None, None

            if exc_dict.get('constraint_name') == 'ix_account_email':
                error_entity = 'email'
                error_key = 'email.exists'
                meta_value = (
                    self._extracted_account_registration_fields.account_registration_fields.email
                )

            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                entity=error_entity,
                error_key=error_key,
                error_meta={error_entity: meta_value} if meta_value else {},
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'fields': self._extracted_account_registration_fields.account_registration_fields.model_dump()
                },
            ) from exc

        if not account:
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                entity='phone',
                error_key='phone.exists',
            )

        cache = self._request.app['redis']
        if old_email := account.get('old_email'):
            await spawn(
                self._request,
                cache.delete(self.verification_cache_key('email', old_email)),
            )

        account_as_dict = dict(account)
        email = account_as_dict.get('email')

        token = uuid.uuid4().hex
        # Send email verification
        await self.run_and_cache(
            cache,
            self.verification_cache_key('email', email),
            self.send_email_verification,
            account=account_as_dict,
            token=token,
            email=email,
            request=self._request,
        )
        return AccountProtocol(account=account_as_dict)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        # space_type_selector_enabled_timestamp = (
        #     settings.USER_EVENT_PERMISSION_START_DATES.get(
        #         UserEventPermissionType.ALLOWED_TO_SET_SPACE_BOOKING_TYPES,
        #         '',
        #     )
        # )
        # space_calendar_sync_timestamp = settings.USER_EVENT_PERMISSION_START_DATES.get(
        #     UserEventPermissionType.ALLOWED_TO_ACTIVATE_SPACES_WITHOUT_SYNC, ''
        # )
        paid_bookings_cancellation_timestamp = settings.USER_EVENT_PERMISSION_START_DATES.get(
            UserEventPermissionType.ALLOWED_TO_CANCEL_PAID_BOOKINGS_AS_VENDOR,
            '',
        )

        email = funcs.cast(
            self._extracted_account_registration_fields.account_registration_fields.email,
            'varchar',
        )
        first_name = funcs.cast(
            self._extracted_account_registration_fields.account_registration_fields.first_name,
            'varchar',
        )
        last_name = funcs.cast(
            self._extracted_account_registration_fields.account_registration_fields.last_name,
            'varchar',
        )
        phone = funcs.cast(
            normalize_phone(
                self._extracted_account_registration_fields.account_registration_fields.phone
            )
            or None,
            'varchar',
        )
        is_subscribed = funcs.cast(
            self._extracted_account_registration_fields.account_registration_fields.is_subscribed
            or False,
            'boolean',
        )
        locale = funcs.cast(
            self._extracted_account_registration_fields.account_registration_fields.locale
            or LocaleType.NL.value,
            'varchar',
        )
        account_state = funcs.cast(
            self._extracted_account_registration_fields.account_registration_fields.account_state
            or UserRoleStates.BOOKER.value,
            'accountstates',
        )
        allowed_to_set_space_booking_types = funcs.cast(
            True,
            # Uncomment to deny space booking type selection for the new vendors
            # self.has_user_event_permission(
            #     space_type_selector_enabled_timestamp
            # )
            # if space_type_selector_enabled_timestamp
            # else False,
            'boolean',
        )
        allowed_to_activate_spaces_without_sync = funcs.cast(
            True,
            # Uncomment to deny space activation without calendar sync for the new vendors
            # self.has_user_event_permission(space_calendar_sync_timestamp)
            # if space_calendar_sync_timestamp
            # else False,
            'boolean',
        )
        allowed_to_cancel_paid_bookings_as_vendor = funcs.cast(
            self.has_user_event_permission(
                paid_bookings_cancellation_timestamp
            )
            if paid_bookings_cancellation_timestamp
            else False,
            'boolean',
        )

        return {
            'account_state': account_state,
            'allowed_to_activate_spaces_without_sync': allowed_to_activate_spaces_without_sync,
            'allowed_to_cancel_paid_bookings_as_vendor': allowed_to_cancel_paid_bookings_as_vendor,
            'allowed_to_set_space_booking_types': allowed_to_set_space_booking_types,
            'email': email,
            'first_name': first_name,
            'is_subscribed': is_subscribed,
            'last_name': last_name,
            'locale': locale,
            'phone': phone,
        }
