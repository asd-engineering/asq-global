"""
backend.apps.booking.validators.booking_rules_validation
"""

from typing import Any, Dict

from buildpg import funcs, V

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingFieldsProtocol,
    ExtractedBookingEditModeProtocol,
)
from backend.apps.booking.validators.protocols import (
    ValidBookBeforeRulesProtocol,
    ValidBookingLimitProtocol,
    ValidBookingSlotsProtocol,
    ValidSpaceAvailabilityProtocol,
    ValidVenueWorkingTimeProtocol,
    ValidInventoryLimitsProtocol,
    ValidSpaceActivityProtocol,
    ValidAttendeesProtocol,
    ValidMandatoryServicesProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.inventory.stores.protocols import SpaceServiceBalanceProtocol
from backend.apps.order_item.extractors.protocols import (
    ExtractedOrderItemFieldsProtocol,
)
from backend.apps.order_item.types import OrderItemTypes
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class BookBeforeValidator(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingFieldsProtocol |
    ExtractedSpaceIdProtocol -> (
        BookBeforeValidator
    ) -> ValidBookBeforeRulesProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/valid_book_before_rules.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> ValidBookBeforeRulesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            validation_results = await self.run_query(
                'fetchrow_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.book_before',
                error_text=str(exc),
            ) from exc
        else:
            book_before_min_is_valid = validation_results.get(
                'book_before_min_is_valid'
            )
            book_before_max_is_valid = validation_results.get(
                'book_before_max_is_valid'
            )

            if is_allowed := all(
                [book_before_min_is_valid, book_before_max_is_valid]
            ):
                return ValidBookBeforeRulesProtocol(is_allowed=is_allowed)

            raise exceptions.ConflictStateError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.book_before_max_violation'
                if book_before_min_is_valid
                else 'booking.book_before_min_violation',
                error_text='Booking slots violate BOOK_BEFORE_MAX_TH validation rule'
                if book_before_min_is_valid
                else 'Booking slots violate BOOK_BEFORE_MIN_TH validation rule',
                error_meta={
                    'space_id': self._extracted_space_id.space_id,
                    'booking_start': f'{self._extracted_booking_fields.booking_fields.booking_start:%d %b %Y, %H:%M}',
                    'booking_end': f'{self._extracted_booking_fields.booking_fields.booking_end:%d %b %Y, %H:%M}',
                },
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        booking_start = funcs.cast(
            self._extracted_booking_fields.booking_fields.booking_start,
            'timestamp',
        )
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'booking_start': booking_start,
            'space_id': space_id,
            'timezone': timezone,
        }


class SpaceActivityValidator(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol |
    ExtractedAccountIdProtocol -> (
        SpaceActivityValidator
    ) -> ValidSpaceActivityProtocol
    """

    SQL_FILE_PATH: str = 'apps/space/queries/specific_space.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_account_id: ExtractedAccountIdProtocol

    async def output(self) -> ValidSpaceActivityProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            space = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.space_activity',
                error_text=str(exc),
            ) from exc
        else:
            space = dict(space) if space else {}
            if is_allowed := space.get('is_active', False):
                return ValidSpaceActivityProtocol(is_allowed=is_allowed)

            raise exceptions.ConflictStateError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.space_not_active',
                error_text='Space is not active',
                error_meta={
                    'space_id': self._extracted_space_id.space_id,
                },
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('s.space_id') == funcs.cast(
            self._extracted_space_id.space_id, 'int'
        )
        account_id = funcs.cast(self._extracted_account_id.account_id, 'int')
        only_advertised_prices = funcs.cast(False, 'boolean')

        return {
            'account_id': account_id,
            'only_advertised_prices': only_advertised_prices,
            'where': where_clause,
        }


class BookingLimitValidator(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingFieldsProtocol |
    ExtractedBookingEditModeProtocol |
    ExtractedSpaceIdProtocol -> ( BookingLimitValidator ) -> ValidBookingLimitProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/valid_booking_limit.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_edit_mode: ExtractedBookingEditModeProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> ValidBookingLimitProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            is_valid = await self.run_query('fetchval_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.booking_limit',
                error_text=str(exc),
            ) from exc
        else:
            # True means the booking limit is valid,
            # None means there are no bookings for selected space - limit is valid
            # False means the limit is surpassed
            if is_valid or is_valid is None:
                return ValidBookingLimitProtocol(is_valid=True)

            raise exceptions.ConflictStateError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.booking_limit_violation',
                error_text='Booking limit rule is violated',
                error_meta={
                    'space_id': self._extracted_space_id.space_id,
                    'booking_start': f'{self._extracted_booking_fields.booking_fields.booking_start:%d %b %Y, %H:%M}',
                },
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        booking_start = funcs.cast(
            self._extracted_booking_fields.booking_fields.booking_start,
            'timestamp',
        )
        booking_id = funcs.cast(
            self._extracted_booking_edit_mode.booking_edit_mode.booking_id
            if self._extracted_booking_edit_mode.booking_edit_mode
            else None,
            'int',
        )
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'booking_id': booking_id,
            'booking_start': booking_start,
            'space_id': space_id,
            'timezone': timezone,
        }


class AttendeesValidator(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingFieldsProtocol |
    ExtractedSpaceIdProtocol |
    ExtractedOrderItemFieldsProtocol -> ( AttendeesValidator ) -> ValidAttendeesProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/valid_attendees.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_order_items_fields: ExtractedOrderItemFieldsProtocol

    async def output(self) -> ValidAttendeesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        space_configuration_id = next(
            (
                order_item.reference_id
                for order_item in self._extracted_order_items_fields.order_item_fields
                if order_item.order_item_type == OrderItemTypes.CONFIGURATION
            ),
            None,
        )
        if not space_configuration_id:
            return ValidAttendeesProtocol(is_valid=False)

        sql_values = self._prepare_sql_values(space_configuration_id)

        try:
            is_valid = await self.run_query('fetchval_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.booking_attendees_violation',
                error_text=str(exc),
            ) from exc
        else:
            # True means the booking limit is valid,
            # False means the limit is surpassed
            if is_valid is True:
                return ValidAttendeesProtocol(is_valid=True)

            raise exceptions.ConflictStateError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.booking_attendees_violation',
                error_text='Booking attendees rule is violated',
                error_meta={
                    'space_id': self._extracted_space_id.space_id,
                    'attendees': self._extracted_booking_fields.booking_fields.attendees,
                },
            )

    def _prepare_sql_values(
        self, space_configuration_id: int
    ) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        space_configuration_id = funcs.cast(space_configuration_id, 'int')
        attendees = funcs.cast(
            self._extracted_booking_fields.booking_fields.attendees, 'int'
        )

        return {
            'attendees': attendees,
            'space_configuration_id': space_configuration_id,
            'space_id': space_id,
        }


class SpaceBookingSlotsValidator(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingFieldsProtocol |
    ExtractedBookingEditModeProtocol |
    ExtractedSpaceIdProtocol -> (
        SpaceBookingSlotsValidator
    ) -> ValidBookingSlotsProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/valid_space_booking_slots.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_edit_mode: ExtractedBookingEditModeProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> ValidBookingSlotsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            has_overlapped_slots = await self.run_query(
                'fetch_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.overlapping_slots',
                error_text=str(exc),
            ) from exc
        else:
            if has_overlapped_slots:
                raise exceptions.ConflictStateError(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity=self.__class__.__name__,
                    error_key='booking.space_slots_violated',
                    error_text='This space has another bookings for the selected slots',
                    error_meta={
                        'space_id': self._extracted_space_id.space_id,
                        'booking_start': (
                            f'{self._extracted_booking_fields.booking_fields.booking_start:%d %b %Y, %H:%M}'
                        ),
                        'booking_end': f'{self._extracted_booking_fields.booking_fields.booking_end:%d %b %Y, %H:%M}',
                    },
                )
            return ValidBookingSlotsProtocol(is_valid=True)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_start = funcs.cast(
            self._extracted_booking_fields.booking_fields.booking_start,
            'timestamp',
        )
        booking_end = funcs.cast(
            self._extracted_booking_fields.booking_fields.booking_end,
            'timestamp',
        )
        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        booking_id = funcs.cast(
            self._extracted_booking_edit_mode.booking_edit_mode.booking_id
            if self._extracted_booking_edit_mode.booking_edit_mode
            else None,
            'int',
        )
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'booking_end': booking_end,
            'booking_id': booking_id,
            'booking_start': booking_start,
            'space_id': space_id,
            'timezone': timezone,
        }


class VenueBookingSlotsValidator(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingFieldsProtocol |
    ExtractedBookingEditModeProtocol |
    ExtractedVenueIdProtocol -> (
        VenueBookingSlotsValidator
    ) -> ValidBookingSlotsProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/valid_venue_booking_slots.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_edit_mode: ExtractedBookingEditModeProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> ValidBookingSlotsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            has_overlapped_slots = await self.run_query(
                'fetch_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.overlapping_slots',
                error_text=str(exc),
            ) from exc
        else:
            if has_overlapped_slots:
                raise exceptions.ConflictStateError(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity=self.__class__.__name__,
                    error_key='booking.venue_slots_violated',
                    error_text='This venue has another bookings for the selected slots',
                    error_meta={
                        'venue_id': self._extracted_venue_id.venue_id,
                        'booking_start': (
                            f'{self._extracted_booking_fields.booking_fields.booking_start:%d %b %Y, %H:%M}'
                        ),
                        'booking_end': f'{self._extracted_booking_fields.booking_fields.booking_end:%d %b %Y, %H:%M}',
                    },
                )
            return ValidBookingSlotsProtocol(is_valid=True)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_start = funcs.cast(
            self._extracted_booking_fields.booking_fields.booking_start,
            'timestamp',
        )
        booking_end = funcs.cast(
            self._extracted_booking_fields.booking_fields.booking_end,
            'timestamp',
        )
        venue_id = funcs.cast(self._extracted_venue_id.venue_id, 'int')
        booking_id = funcs.cast(
            self._extracted_booking_edit_mode.booking_edit_mode.booking_id
            if self._extracted_booking_edit_mode.booking_edit_mode
            else None,
            'int',
        )
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'booking_end': booking_end,
            'booking_id': booking_id,
            'booking_start': booking_start,
            'timezone': timezone,
            'venue_id': venue_id,
        }


class SpaceAvailabilityValidator(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingFieldsProtocol |
    ExtractedSpaceIdProtocol -> (
        SpaceAvailabilityValidator
    ) -> ValidSpaceAvailabilityProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/valid_space_availability.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> ValidSpaceAvailabilityProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            has_overlapping_slots = await self.run_query(
                'fetchrow_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.space_availability',
                error_text=str(exc),
            ) from exc
        else:
            if has_overlapping_slots:
                raise exceptions.ConflictStateError(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity=self.__class__.__name__,
                    error_key='booking.space_availability_violated',
                    error_text='Space availability rule is violated',
                    error_meta={
                        'space_id': self._extracted_space_id.space_id,
                        'booking_start': (
                            f'{self._extracted_booking_fields.booking_fields.booking_start:%d %b %Y, %H:%M}'
                        ),
                        'booking_end': f'{self._extracted_booking_fields.booking_fields.booking_end:%d %b %Y, %H:%M}',
                    },
                )

            return ValidSpaceAvailabilityProtocol(is_valid=True)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_start = funcs.cast(
            self._extracted_booking_fields.booking_fields.booking_start,
            'timestamp',
        )
        booking_end = funcs.cast(
            self._extracted_booking_fields.booking_fields.booking_end,
            'timestamp',
        )
        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'booking_end': booking_end,
            'booking_start': booking_start,
            'space_id': space_id,
            'timezone': timezone,
        }


class VenueWorkingTimeBySpaceIdValidator(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingFieldsProtocol |
    ExtractedSpaceIdProtocol |
    ValidSpaceAvailabilityProtocol -> (
        VenueWorkingTimeBySpaceIdValidator
    ) -> ValidVenueWorkingTimeProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/booking/queries/valid_venue_working_time_by_space_id.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _valid_space_availability: ValidSpaceAvailabilityProtocol

    async def output(self) -> ValidVenueWorkingTimeProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            are_valid = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.working_time',
                error_text=str(exc),
            ) from exc
        else:
            if not are_valid:
                raise exceptions.ConflictStateError(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity=self.__class__.__name__,
                    error_key='booking.venue_working_time_violated',
                    error_text='Venue working time is violated',
                    error_meta={
                        'space_id': self._extracted_space_id.space_id,
                        'booking_start': (
                            f'{self._extracted_booking_fields.booking_fields.booking_start:%d %b %Y, %H:%M}'
                        ),
                        'booking_end': f'{self._extracted_booking_fields.booking_fields.booking_end:%d %b %Y, %H:%M}',
                    },
                )

            return ValidVenueWorkingTimeProtocol(is_valid=True)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_start = funcs.cast(
            self._extracted_booking_fields.booking_fields.booking_start,
            'timestamp',
        )
        booking_end = funcs.cast(
            self._extracted_booking_fields.booking_fields.booking_end,
            'timestamp',
        )
        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'booking_end': booking_end,
            'booking_start': booking_start,
            'space_id': space_id,
            'timezone': timezone,
        }


class VenueWorkingTimeByVenueIdValidator(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingFieldsProtocol |
    ExtractedVenueIdProtocol -> (
        VenueWorkingTimeByVenueIdValidator
    ) -> ValidVenueWorkingTimeProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/booking/queries/valid_venue_working_time_by_venue_id.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> ValidVenueWorkingTimeProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            record = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.working_time',
                error_text=str(exc),
            ) from exc
        else:
            if not record:
                raise exceptions.ConflictStateError(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity=self.__class__.__name__,
                    error_key='booking.venue_working_time_violated',
                    error_text='Venue working time is violated',
                    error_meta={
                        'venue_id': self._extracted_venue_id.venue_id,
                        'booking_start': (
                            f'{self._extracted_booking_fields.booking_fields.booking_start:%d %b %Y, %H:%M}'
                        ),
                        'booking_end': f'{self._extracted_booking_fields.booking_fields.booking_end:%d %b %Y, %H:%M}',
                    },
                )
            return ValidVenueWorkingTimeProtocol(is_valid=True)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_start = funcs.cast(
            self._extracted_booking_fields.booking_fields.booking_start,
            'timestamp',
        )
        booking_end = funcs.cast(
            self._extracted_booking_fields.booking_fields.booking_end,
            'timestamp',
        )
        venue_id = funcs.cast(self._extracted_venue_id.venue_id, 'int')

        return {
            'booking_end': booking_end,
            'booking_start': booking_start,
            'venue_id': venue_id,
        }


class InventoryLimitsValidator(Flowable):
    """
    ExtractedOrderItemFieldsProtocol |
    SpaceServiceBalanceProtocol -> (
        InventoryLimitsValidator
    ) -> ValidInventoryLimitsProtocol
    """

    # Inputs
    _extracted_order_item_fields: ExtractedOrderItemFieldsProtocol
    _space_service_balance: SpaceServiceBalanceProtocol

    async def output(self) -> ValidInventoryLimitsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        space_service_balance_records = (
            self._space_service_balance.space_service_balance_records
        )

        # define the list of unlimited services
        unlimited_service_ids = [
            balance.system_service_id
            for balance in space_service_balance_records
            if not balance.is_inventory_enabled and not balance.max_inventory
        ]

        # define the dictionary with the inventory limits of the quantifiable services
        remaining_inventories = {
            balance.system_service_id: balance.remaining_inventory
            for balance in space_service_balance_records
            if balance.system_service_id not in unlimited_service_ids
        }
        if not remaining_inventories:
            # if there is no services which must be inventory validated
            return ValidInventoryLimitsProtocol(is_valid=True)

        order_items = self._extracted_order_item_fields.order_item_fields

        if is_within_inventory_limits := all(
            order_item.quantity
            <= remaining_inventories.get(order_item.reference_id, 0)
            for order_item in order_items
            if order_item.order_item_type == OrderItemTypes.SERVICE
            and order_item.reference_id not in unlimited_service_ids
        ):
            return ValidInventoryLimitsProtocol(
                is_valid=is_within_inventory_limits
            )

        raise exceptions.ConflictStateError(
            error_type=exceptions.ErrorTypes.VALIDATION,
            entity=self.__class__.__name__,
            error_key='booking.inventory_limits_violated',
            error_text='The specified services exceed the inventory limits',
            error_meta={
                'order_item_fields': [
                    item.model_dump() for item in order_items
                ],
                'remaining_inventories': remaining_inventories,
            },
        )


class MandatoryServicesValidator(Flowable, SQLReadingMixin):
    """
    ExtractedOrderItemFieldsProtocol |
    ExtractedSpaceIdProtocol |
    DBConnectedProtocol -> (
        MandatoryServicesValidator
    ) -> ValidMandatoryServicesProtocol
    """

    SQL_FILE_PATH: str = 'apps/venue_service/queries/all_mandatory_venue_services_by_space_id.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_order_item_fields: ExtractedOrderItemFieldsProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> ValidMandatoryServicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            mandatory_services = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.mandatory_services',
                error_text=str(exc),
            ) from exc
        else:
            mandatory_services_ids = [
                item['system_service_id']
                for item in mandatory_services
                if not item['space_id']
                or item['space_id'] == self._extracted_space_id.space_id
            ]
            requested_service_ids = [
                item.reference_id
                for item in self._extracted_order_item_fields.order_item_fields
                if item.order_item_type == OrderItemTypes.SERVICE
            ]

            for mandatory_service_id in mandatory_services_ids:
                if mandatory_service_id not in requested_service_ids:
                    raise exceptions.ConflictStateError(
                        error_type=exceptions.ErrorTypes.VALIDATION,
                        entity=self.__class__.__name__,
                        error_key='booking.mandatory_services_violated',
                        error_text='Mandatory services are not selected',
                        error_meta={
                            'space_id': self._extracted_space_id.space_id,
                            'mandatory_service_id': mandatory_service_id,
                        },
                    )

            return ValidMandatoryServicesProtocol(is_valid=True)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')

        return {
            'space_id': space_id,
        }
