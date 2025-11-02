"""
backend.apps.account.stores.verified_email
"""

from typing import Any, Dict

from buildpg import Values, funcs

from backend.apps.account.extractors.protocols import (
    ExtractedTokenEmailProtocol,
    ExtractedWebsocketsProtocol,
)
from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.main import logger
from backend.reflow import Flowable
from backend.utils import exceptions


class VerifiedEmail(Flowable, SQLReadingMixin, AccountMixin):
    """
    DBConnectedProtocol |
    AccountProtocol |
    ExtractedTokenEmailProtocol |
    ExtractedWebsocketsProtocol -> (
        VerifiedEmail
    ) -> AccountProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/validate_account_email.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _account: AccountProtocol
    _extracted_token_email: ExtractedTokenEmailProtocol
    _extracted_websockets: ExtractedWebsocketsProtocol

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()
        email = sql_values.pop('email')

        # update account record (set email verified)
        try:
            updated_account = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'account_id': self._account.account.account_id},
            ) from exc

        cache = self._request.app['redis']
        # set access and refresh tokens to Redis
        account_dict = await self._account_with_tokens(
            cache, dict(updated_account)
        )

        websockets = self._extracted_websockets.websockets.get(
            str(self._account.account.account_id), ()
        )
        for ws in websockets:
            try:
                if not ws.closed:
                    await ws.send_json(
                        {'event': 'authorization', 'data': account_dict}
                    )
            except RuntimeError as exc:
                logger.warning(exc)

        account_dict['websockets_connected'] = bool(websockets)

        # delete verification request key from cache
        await cache.delete(
            self.verification_cache_key(
                'email', self._extracted_token_email.new_email
            )
        )

        if (
            self._extracted_token_email.old_email
            == self._extracted_token_email.new_email
            or (
                self._extracted_token_email.old_email
                and not self._extracted_token_email.new_email
            )
        ):
            # send welcome email only for the first registration (do not send if the user email is updated)
            await self.send_welcome_email(
                account_dict, self._request, email, cache=cache
            )

        return AccountProtocol(account=AccountModel(**account_dict))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(self._account.account.account_id, 'int')
        email = (
            self._extracted_token_email.new_email
            or self._extracted_token_email.old_email
        )
        if (
            self._extracted_token_email.old_email
            == self._extracted_token_email.new_email
        ):
            values = Values(
                email_verified=funcs.cast(True, 'boolean'),
                email=funcs.cast(None, 'varchar'),
                is_pending_update=funcs.cast(None, 'boolean'),
            )
        else:
            values = Values(
                email_verified=funcs.cast(True, 'boolean'),
                email=funcs.cast(email, 'varchar'),
                is_pending_update=funcs.cast(False, 'boolean'),
            )

        return {
            'account_id': account_id,
            'email': email,
            'values': values,
        }
