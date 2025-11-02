"""
backend.apps.account.stores.verified_phone_with_link
"""

import json
from typing import Any, Dict

from buildpg import Values, funcs

from backend.apps.account.extractors.protocols import (
    ExtractedWebsocketsProtocol,
    ExtractedTokenPhoneProtocol,
)
from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.main import logger
from backend.reflow import Flowable
from backend.utils import exceptions


class VerifiedPhoneWithLink(Flowable, SQLReadingMixin, AccountMixin):
    """
    DBConnectedProtocol |
    ExtractedTokenPhoneProtocol |
    ExtractedWebsocketsProtocol -> (
        VerifiedPhoneWithLink
    ) -> AccountProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/validate_account_phone.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_token_phone: ExtractedTokenPhoneProtocol
    _extracted_websockets: ExtractedWebsocketsProtocol

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        cache = self._request.app['redis']
        cached_data = await cache.get(
            self.verification_cache_key(
                'phone', self._extracted_token_phone.phone
            )
        )
        request_headers = self._request.headers

        # block phone verification for Prerender crawlers
        request_user_agent: str = request_headers.get('User-Agent', '')
        if 'Prerender' in request_user_agent:
            return AccountProtocol(account=None)

        # prepare values for update
        if cached_data:
            cached_data = json.loads(cached_data)
            account_phone_number = cached_data.get('phone') or cached_data.get(
                'account', {}
            ).get('phone')
            account = cached_data.get('account') or {}
            account_id = account.get('account_id')

            if account_phone_number:
                sql_values = self._prepare_sql_values(
                    account, account_phone_number
                )

                try:
                    updated_account_record = await self.run_query(
                        'fetchrow_b', **sql_values
                    )
                except Exception as exc:
                    raise exceptions.RecordUpdatingError(
                        entity=self.__class__.__name__,
                        error_text=str(exc),
                        error_meta={'account_id': account_id},
                    ) from exc

                # set new access and refresh tokens to cache
                account_with_tokens = await self._account_with_tokens(
                    cache, dict(updated_account_record)
                )

                # TODO: How to delete previous access and refresh tokens?
                # TODO: How to delete phone code key from Redis?

                websockets = self._extracted_websockets.websockets.get(
                    str(account_id), ()
                )
                for ws in websockets:
                    try:
                        if not ws.closed:
                            await ws.send_json(
                                {
                                    'event': 'verification',
                                    'data': account_with_tokens,
                                }
                            )
                    except RuntimeError as exc:
                        logger.warning(exc)

                account_with_tokens['websockets_connected'] = bool(websockets)

                # delete key from cache
                await cache.delete(
                    self.verification_cache_key(
                        'phone', self._extracted_token_phone.phone
                    )
                )

                return AccountProtocol(
                    account=AccountModel(**account_with_tokens)
                )

        # If no phone token was cached or code is expired
        raise exceptions.JsonBadRequest(
            error_type=exceptions.ErrorTypes.VALIDATION,
            entity=self.__class__.__name__,
            error_key='account.link_incorrect',
            error_text='Token is incorrect or expired',
        )

    @staticmethod
    def _prepare_sql_values(
        account: Dict[str, Any], account_phone_number: str
    ) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(account.get('account_id'), 'int')
        if account.get('is_pending_update', False):
            values = Values(
                phone_verified=funcs.cast(True, 'boolean'),
                phone=funcs.cast(account_phone_number, 'varchar'),
                is_pending_update=funcs.cast(False, 'boolean'),
            )
        else:
            values = Values(
                phone_verified=funcs.cast(True, 'boolean'),
                phone=funcs.cast(None, 'varchar'),
                is_pending_update=funcs.cast(None, 'boolean'),
            )

        return {
            'account_id': account_id,
            'values': values,
        }
