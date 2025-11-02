"""
backend.apps.account.stores.specific_account
"""

from typing import Any, Dict

from buildpg import V, funcs
from sentry_sdk import configure_scope

from backend.apps.account.extractors.protocols import (
    ExtractedTokenEmailProtocol,
    ExtractedAccountIdProtocol,
)
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.booking_account.types import BookingAccountRelationTypes
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.role.role_type import RoleType
from backend.reflow import Flowable
from backend.utils import exceptions


class _SpecificAccount(Flowable, SQLReadingMixin):
    """
    ... |
    DBConnectedProtocol -> ( _SpecificAccount ) -> AccountProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/specific_account.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()
        error_payload = sql_values.pop('error_payload')

        try:
            account = await self.run_query('fetchrow_b', **sql_values)

            if account:
                # Setup Sentry User Context
                with configure_scope() as scope:
                    scope.user = {
                        'email': account['email'],
                        'id': account['account_id'],
                    }
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if account is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={error_payload['key']: error_payload['value']},
                )

        return AccountProtocol(account=dict(account))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        raise NotImplementedError()


class SpecificAccountById(_SpecificAccount):
    """
    ExtractedAccountIdProtocol |
    DBConnectedProtocol -> ( SpecificAccountById ) -> AccountProtocol
    """

    # Inputs
    _extracted_account_id: ExtractedAccountIdProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return super().is_active() and hasattr(self, '_extracted_account_id')

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('a.account_id') == funcs.cast(
            self._extracted_account_id.account_id, 'int'
        )

        return {
            'error_payload': {
                'key': 'account_id',
                'value': self._extracted_account_id.account_id,
            },
            'where': where_clause,
        }


class SpecificAccountByEmail(_SpecificAccount):
    """
    ExtractedTokenEmailProtocol |
    DBConnectedProtocol -> ( SpecificAccountByEmail ) -> AccountProtocol
    """

    # Inputs
    _extracted_token_email: ExtractedTokenEmailProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return super().is_active() and hasattr(self, '_extracted_token_email')

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        email = (
            self._extracted_token_email.old_email
            or self._extracted_token_email.new_email
        )
        where_clause = V('a.email') == funcs.cast(email, 'varchar')

        return {
            'error_payload': {'key': 'email', 'value': email},
            'where': where_clause,
        }


class SpecificVendorAccountByBookingId(_SpecificAccount):
    """
    ExtractedBookingIdProtocol |
    DBConnectedProtocol -> ( SpecificVendorAccountByBookingId ) -> AccountProtocol
    """

    # Inputs
    _extracted_booking_id: ExtractedBookingIdProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return super().is_active() and hasattr(self, '_extracted_booking_id')

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = funcs.AND(
            V('b.booking_id')
            == funcs.cast(self._extracted_booking_id.booking_id, 'int'),
            V('r.role_type') == funcs.cast(RoleType.OWNER.value, 'roletype'),
        )

        return {
            'error_payload': {
                'key': 'booking_id',
                'value': self._extracted_booking_id.booking_id,
            },
            'where': where_clause,
        }


class SpecificBookerAccountByBookingId(_SpecificAccount):
    """
    ExtractedBookingIdProtocol |
    DBConnectedProtocol -> ( SpecificBookerAccountByBookingId ) -> AccountProtocol
    """

    # Inputs
    _extracted_booking_id: ExtractedBookingIdProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return super().is_active() and hasattr(self, '_extracted_booking_id')

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = funcs.AND(
            V('b2.booking_id')
            == funcs.cast(self._extracted_booking_id.booking_id, 'int'),
            V('rba.relation_type')
            == funcs.cast(
                BookingAccountRelationTypes.BOOKER.value,
                'bookingaccountrelationtypes',
            ),
        )

        return {
            'error_payload': {
                'key': 'booking_id',
                'value': self._extracted_booking_id.booking_id,
            },
            'where': where_clause,
        }
