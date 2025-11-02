"""
backend.apps.space.stores.updated_space
"""

from typing import Any, Dict

from buildpg import MultipleValues, Values, funcs

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.organisation_reliability_rating.stores.protocols import (
    OrganisationRatingProtocol,
)
from backend.apps.role.role_type import RoleType
from backend.apps.space.extractors.protocols import (
    ExtractedSpaceUpdateFieldsProtocol,
    ExtractedSpaceIdProtocol,
)
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedSpace(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol |
    OrganisationRatingProtocol |
    ExtractedSpaceUpdateFieldsProtocol -> ( UpdatedSpace ) ->
        SpaceProtocol
    """

    SQL_FILE_PATH: str = 'apps/space/queries/updated_space.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _organisation_rating: OrganisationRatingProtocol
    _space_fields: ExtractedSpaceUpdateFieldsProtocol

    async def output(self) -> SpaceProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            space = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'space_id': self._extracted_space_id.space_id,
                    'fields': self._space_fields.space_fields,
                },
            ) from exc
        else:
            if not space:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={'space_id': self._extracted_space_id.space_id},
                )
            return SpaceProtocol(space=SpaceModel(**space))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        fields = self._space_fields.space_fields
        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        values = [
            Values(
                internal_name=funcs.cast(fields.internal_name, 'varchar'),
                space_description=funcs.cast(
                    fields.space_description, 'varchar'
                ),
                access_instructions=funcs.cast(
                    fields.access_instructions, 'varchar'
                ),
                booking_limit=funcs.cast(fields.booking_limit, 'int'),
                space_size=funcs.cast(fields.space_size, 'int'),
                has_discount=funcs.cast(fields.has_discount, 'bool'),
                discount_percentage=funcs.cast(
                    fields.discount_percentage, 'int'
                ),
                discount_description=funcs.cast(
                    fields.discount_description, 'varchar'
                ),
                wifi_name=funcs.cast(fields.wifi_name, 'varchar'),
                wifi_code=funcs.cast(fields.wifi_code, 'varchar'),
                space_booking_type=funcs.cast(
                    fields.space_booking_type,
                    'spacebookingtypes',
                ),
                cancellation_th=funcs.cast(fields.cancellation_th, 'int'),
                book_before_min_th=funcs.cast(
                    fields.book_before_min_th, 'int'
                ),
                host_approval_th=funcs.cast(fields.host_approval_th, 'int'),
                short_day_price=funcs.cast(fields.short_day_price, 'float'),
                half_day_price=funcs.cast(fields.half_day_price, 'float'),
                day_price=funcs.cast(fields.day_price, 'float'),
                full_day_price=funcs.cast(fields.full_day_price, 'float'),
                service_break=funcs.cast(fields.service_break, 'int'),
                preparation_time=funcs.cast(fields.preparation_time, 'int'),
                is_active=funcs.cast(fields.is_active, 'bool'),
                is_afterpay_allowed=funcs.cast(
                    fields.is_afterpay_allowed, 'bool'
                ),
                is_payment_options_selectable=funcs.cast(
                    fields.is_payment_options_selectable, 'bool'
                ),
            )
        ]
        multiple_values = MultipleValues(*values)

        return {
            'space_id': space_id,
            'values': multiple_values,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        account: AccountModel = self._request.get('account')
        fields = self._space_fields.space_fields
        if fields.is_active and account.role_type != RoleType.OWNER.value:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_key='role_type.not_valid',
                error_text='Only users with role `OWNER` can activate the space',
            )

        organisation_rating = self._organisation_rating.rating
        if (
            fields.is_active
            and organisation_rating
            and organisation_rating.score == 0
        ):
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_key='onboarding.space_activation_not_allowed',
                error_text='Space can not be activated when organisation rating is 0',
            )
