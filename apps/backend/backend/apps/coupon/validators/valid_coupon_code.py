"""
backend.apps.coupon.validators.valid_coupon_code
"""

import datetime
import json
from typing import Any, Dict, Optional

from aioredis.client import Redis
from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.coupon.extractors.protocols import (
    ExtractedCouponCodeProtocol,
    ExtractedCouponCreationFieldsProtocol,
    ExtractedCouponEditFieldsProtocol,
    ExtractedCouponIdProtocol,
)
from backend.apps.coupon.models import CouponModel
from backend.apps.coupon.stores.protocols import CouponProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class ValidCouponCode(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCouponCodeProtocol |
    ExtractedSpaceIdProtocol -> (
        ValidCouponCode
    ) -> CouponProtocol
    """

    SQL_FILE_PATH = 'apps/coupon/queries/check_coupon_validity.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_coupon_code: ExtractedCouponCodeProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> CouponProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()

        account: Optional[AccountModel] = self._request.get('account')
        account_id = account.account_id if account else None
        cache: Redis = self._request.app['redis']
        key = f'coupon_code_failures:{account_id}'
        cached_coupon_failures = await cache.get(key)
        failures = (
            json.loads(cached_coupon_failures)
            if cached_coupon_failures
            else {'attempts': 0, 'ts_cooldown': None}
        )
        if failures and failures['attempts'] >= 3 and failures['ts_cooldown']:
            cooldown_left = int(
                (failures['ts_cooldown'] - datetime.datetime.now().timestamp())
                / 60
            )

            if cooldown_left > 0:
                raise exceptions.TooManyRequestsError(
                    entity=self.__class__.__name__,
                    error_text='Too many invalid coupon code requests',
                    error_meta={
                        'attempts': failures['attempts'],
                        'cooldown_left': cooldown_left,
                    },
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    error_key='coupon.too_many_invalid_requests',
                )

        sql_values = self._prepare_sql_values(account_id)

        try:
            coupon = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if not coupon:
                # increment failures counter and set cooldown timestamp
                failures['attempts'] += 1
                failures['ts_cooldown'] = (
                    (
                        datetime.datetime.now()
                        + datetime.timedelta(
                            seconds=settings.COUPON_FAILURE_COOLDOWN
                        )
                    ).timestamp()
                    if failures['attempts'] >= 3
                    else None
                )
                await cache.set(key, json.dumps(failures))

                raise exceptions.JsonBadRequest(
                    entity=self.__class__.__name__,
                    error_text='Bad coupon code',
                    error_meta={
                        'coupon_code': self._extracted_coupon_code.coupon_code
                    },
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    error_key='coupon.not_valid',
                )
            else:
                # reset failures counter
                await cache.delete(key)

            return CouponProtocol(coupon=CouponModel(**coupon))

    def _prepare_sql_values(self, account_id: Optional[int]) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        coupon_code = funcs.cast(
            self._extracted_coupon_code.coupon_code, 'varchar'
        )
        account_id = funcs.cast(account_id, 'int')
        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')

        return {
            'account_id': account_id,
            'coupon_code': coupon_code,
            'space_id': space_id,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if not self._extracted_space_id.space_id:
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__,
                error_text='Space ID is not provided',
                error_type=exceptions.ErrorTypes.VALIDATION,
            )


class ValidCouponCodeForCreation(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCouponCreationFieldsProtocol |
    ExtractedSpaceIdProtocol |
    ExtractedVenueIdProtocol -> (
        ValidCouponCodeForCreation
    ) -> CouponProtocol
    """

    SQL_FILE_PATH = 'apps/coupon/queries/check_coupon_code_on_creation.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_coupon_creation_fields: ExtractedCouponCreationFieldsProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> CouponProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            existing_coupon = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if existing_coupon:
                raise exceptions.JsonBadRequest(
                    entity=self.__class__.__name__,
                    error_text='Coupon code exists',
                    error_meta={
                        'coupon_code': self._extracted_coupon_creation_fields.coupon_fields.coupon_code
                    },
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    error_key='coupon.not_valid',
                )

            return CouponProtocol(coupon=existing_coupon)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        coupon_code = funcs.cast(
            self._extracted_coupon_creation_fields.coupon_fields.coupon_code,
            'varchar',
        )
        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        venue_id = funcs.cast(self._extracted_venue_id.venue_id, 'int')

        return {
            'coupon_code': coupon_code,
            'space_id': space_id,
            'venue_id': venue_id,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if not any(
            [
                self._extracted_space_id.space_id,
                self._extracted_venue_id.venue_id,
            ]
        ):
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__,
                error_text='Space ID or Venue ID is not provided',
                error_type=exceptions.ErrorTypes.VALIDATION,
            )

        if all(
            [
                self._extracted_space_id.space_id,
                self._extracted_venue_id.venue_id,
            ]
        ):
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__,
                error_text='Space ID or Venue ID must be provided, but not both',
                error_type=exceptions.ErrorTypes.VALIDATION,
            )


class ValidCouponCodeForEditing(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCouponEditFieldsProtocol |
    ExtractedCouponIdProtocol -> (
        ValidCouponCodeForEditing
    ) -> CouponProtocol
    """

    SQL_FILE_PATH = 'apps/coupon/queries/check_coupon_code_on_editing.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_coupon_editing_fields: ExtractedCouponEditFieldsProtocol
    _extracted_coupon_id: ExtractedCouponIdProtocol

    async def output(self) -> CouponProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            not self._extracted_coupon_editing_fields.coupon_fields.coupon_code
            or not self._extracted_coupon_id.coupon_id
        ):
            # no code to check, allow editing
            return CouponProtocol(coupon=None)

        sql_values = self._prepare_sql_values()

        try:
            existing_coupon = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if existing_coupon:
                raise exceptions.JsonBadRequest(
                    entity=self.__class__.__name__,
                    error_text='Coupon code exists',
                    error_meta={
                        'coupon_code': self._extracted_coupon_editing_fields.coupon_fields.coupon_code
                    },
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    error_key='coupon.not_valid',
                )

            return CouponProtocol(coupon=existing_coupon)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        coupon_code = funcs.cast(
            self._extracted_coupon_editing_fields.coupon_fields.coupon_code,
            'varchar',
        )
        account: AccountModel = self._request.get('account')
        organisation_id = funcs.cast(account.organisation_id, 'int')
        coupon_id = funcs.cast(self._extracted_coupon_id.coupon_id, 'int')

        return {
            'coupon_code': coupon_code,
            'coupon_id': coupon_id,
            'organisation_id': organisation_id,
        }
