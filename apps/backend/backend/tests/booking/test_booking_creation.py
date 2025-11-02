"""
backend.tests.test_booking_creation
"""

import datetime
import random

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.booking.stores.booking_calculation import BookingCalculation
from backend.apps.booking.stores.created_space_booking import (
    CreatedSpaceBooking,
)
from backend.apps.booking.stores.protocols import (
    BookingProtocol,
    BookingTypeProtocol,
)
from backend.apps.booking.types import BookingTypes, BookingStatusTypes
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingFieldsProtocol,
    ExtractedBookingEditModeProtocol,
)
from backend.apps.booking.validators.models import (
    BookingInputModel,
    BookingEditModeModel,
)
from backend.apps.booking.validators.protocols import (
    ValidVenueWorkingTimeProtocol,
    ValidBookingSlotsProtocol,
    ValidBookBeforeRulesProtocol,
    ValidBookingLimitProtocol,
    ValidInventoryLimitsProtocol,
    ValidSpaceActivityProtocol,
    ValidAttendeesProtocol,
    ValidMandatoryServicesProtocol,
)
from backend.apps.calendar.stores.protocols import CalendarEventsProtocol
from backend.apps.coupon.extractors.protocols import ExtractedCouponIdProtocol
from backend.apps.coupon.stores.protocols import CouponProtocol
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.apps.order_item.extractors.protocols import (
    ExtractedOrderItemFieldsProtocol,
)
from backend.apps.order_item.types import OrderItemTypes
from backend.apps.order_item.validators.models import OrderItemInputModel
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space.types import SpaceBookingTypes
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.main import settings
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError


BOOKING_START = datetime.datetime.now() + datetime.timedelta(days=5)
BOOKING_END = BOOKING_START + datetime.timedelta(hours=4)
OFFER_VALIDITY_TIME = 72


@pytest.mark.asyncio
class TestCreatedSpaceBooking:
    _extracted_fields = {
        'space_id': 1,
        'space_configuration_id': 1,
        'booking_start': f'{BOOKING_START:%Y-%m-%d %H:%M}',
        'booking_end': f'{BOOKING_END:%Y-%m-%d %H:%M}',
        'attendees': 2,
        'order_items': [
            {'reference_id': 1, 'price': 500.0, 'order_item_type': 'SPACE'},
            {
                'reference_id': 2,
                'price': 20.0,
                'order_item_type': 'CONFIGURATION',
            },
            {
                'reference_id': 15,
                'price': 20.0,
                'order_item_type': 'SERVICE',
                'quantity': 2,
            },
            {
                'price': 15.0,
                'order_item_type': 'CUSTOM',
                'quantity': 1,
                'order_item_description': 'X-mas tree',
            },
        ],
    }

    @staticmethod
    async def _get_booking_calculation_protocol(
        db_protocol_rollback,  # conftest fixture
        space_id,
        configuration_id,
        max_guests,
        service_id,
        request,
        test_case,
    ):
        calculation_store = BookingCalculation(request=request)
        booking_start = BOOKING_START
        booking_end = BOOKING_END

        if test_case == 'direct_booking_short_reservation_time':
            booking_start = datetime.datetime.now() + datetime.timedelta(
                hours=12
            )
            booking_end = booking_start + datetime.timedelta(hours=1)

        extracted_booking_fields_protocol = ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel.model_validate(
                {
                    'space_id': space_id,
                    'booking_start': f'{booking_start:%Y-%m-%d %H:%M}',
                    'booking_end': f'{booking_end:%Y-%m-%d %H:%M}',
                    'attendees': random.randint(1, max_guests),
                }
            )
        )
        calculation_store.input(extracted_booking_fields_protocol)

        order_items = [
            OrderItemInputModel.model_validate(
                {
                    'reference_id': space_id,
                    'order_item_type': OrderItemTypes.SPACE.value,
                    'quantity': 1,
                }
            ),
            OrderItemInputModel.model_validate(
                {
                    'reference_id': configuration_id,
                    'order_item_type': OrderItemTypes.CONFIGURATION.value,
                    'quantity': 1,
                }
            ),
            OrderItemInputModel.model_validate(
                {
                    'reference_id': service_id,
                    'order_item_type': OrderItemTypes.SERVICE.value,
                    'quantity': 1,
                }
            ),
        ]
        extracted_booking_edit_mode_protocol = (
            ExtractedBookingEditModeProtocol(booking_edit_mode=None)
        )
        calculation_store.input(extracted_booking_edit_mode_protocol)
        extracted_order_items_protocol = ExtractedOrderItemFieldsProtocol(
            order_item_fields=order_items
        )
        calculation_store.input(extracted_order_items_protocol)

        calculation_store.input(db_protocol_rollback)
        assert not calculation_store.is_active()

        extracted_coupon_id_protocol = ExtractedCouponIdProtocol(
            coupon_id=None
        )
        calculation_store.input(extracted_coupon_id_protocol)
        assert calculation_store.is_active()

        return await calculation_store.output()

    def _get_extracted_booking_fields_protocol(self, test_case):
        fields = self._extracted_fields.copy()

        if test_case == 'booking_offer':
            customer_info = {
                'email': 'test@gmail.com',
                'full_name': 'Test Test',
                'phone': '+380660001122',
                'comment': 'Fuck this 2020',
            }
            fields['is_offer'] = True
            fields['offer_validity_time'] = OFFER_VALIDITY_TIME
            fields['customer'] = customer_info

        if test_case == 'direct_booking_short_reservation_time':
            booking_start = datetime.datetime.now() + datetime.timedelta(
                hours=12
            )
            booking_end = booking_start + datetime.timedelta(hours=1)
            fields['booking_start'] = f'{booking_start:%Y-%m-%d %H:%M}'
            fields['booking_end'] = f'{booking_end:%Y-%m-%d %H:%M}'
        return ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel.model_validate(fields)
        )

    @staticmethod
    def _get_valid_booking_slots_protocol():
        return ValidBookingSlotsProtocol(is_valid=True)

    @staticmethod
    def _get_valid_venue_working_time_protocol():
        return ValidVenueWorkingTimeProtocol(is_valid=True)

    @staticmethod
    def _get_valid_book_before_rules_protocol():
        return ValidBookBeforeRulesProtocol(is_allowed=True)

    @staticmethod
    def _get_valid_booking_limit_protocol():
        return ValidBookingLimitProtocol(is_valid=True)

    @staticmethod
    def _get_valid_space_activity_protocol():
        return ValidSpaceActivityProtocol(is_allowed=True)

    # Venue booking
    @staticmethod
    async def _get_venue_id(db_protocol_rollback):
        conn = db_protocol_rollback.connection
        venue_id = await conn.fetchval(
            """
            select venue_id from venue order by random() limit 1;
            """
        )
        assert venue_id
        return venue_id

    async def _get_extracted_venue_id_protocol(
        self,
        db_protocol_rollback,  # conftest fixture
        is_fake_venue_id=False,
    ):
        existing_venue_id = await self._get_venue_id(db_protocol_rollback)
        venue_id = 999999 if is_fake_venue_id else existing_venue_id
        return ExtractedVenueIdProtocol(venue_id=venue_id)

    @staticmethod
    def _get_valid_inventory_limits_protocol():
        return ValidInventoryLimitsProtocol(is_valid=True)

    @staticmethod
    async def _get_account(conn, is_host):
        if is_host:
            account = await conn.fetchrow(
                """
                select      a.*
                ,           r.role_type
                ,           aor.organisation_id
                from        account a
                inner join  account_organisation_role aor
                        on  a.account_id = aor.account_id
                inner join  "role" r
                        on  aor.role_id = r.role_id
                where       r.role_type = 'OWNER'
                order by    random()
                limit       1;
                """
            )
        else:
            account = await conn.fetchrow(
                """
                select     a.*, null as role_type, null as organisation_id
                from       account a
                left join  account_organisation_role aor
                       on  a.account_id = aor.account_id
                where      aor.account_id is null
                order by   random()
                limit      1;
                """
            )
        assert account
        return AccountModel.model_validate(account)

    @staticmethod
    async def _get_extracted_booking_edit_mode_protocol(conn, test_case):
        booking_edit_mode = None

        if test_case in (
            'booking_in_edit_mode',
            'booking_in_edit_mode_again',
            'booking_in_edit_mode_for_unpaid_direct_booking',
        ):
            booking_type = BookingTypes.REQUEST.value
            if test_case == 'booking_in_edit_mode_for_unpaid_direct_booking':
                booking_type = BookingTypes.DIRECT.value

            reference_id = await conn.fetchval(
                """
                select  b.booking_id
                from    booking b
                where   b.booking_status = 'PENDING'::bookingstatuses
                and     b.booking_type = $1::bookingtypes
                order by random()
                limit   1;
                """,
                booking_type,
            )
            assert reference_id
            booking_edit_mode = BookingEditModeModel.model_validate(
                {
                    'booking_id': reference_id,
                }
            )

        return ExtractedBookingEditModeProtocol(
            booking_edit_mode=booking_edit_mode
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('direct_booking', not_raises(Exception)),
            ('direct_booking_short_reservation_time', not_raises(Exception)),
            ('booking_request', not_raises(Exception)),
            ('prospect_space', not_raises(Exception)),
            ('booking_in_edit_mode', not_raises(Exception)),
            ('booking_in_edit_mode_again', not_raises(Exception)),
            (
                'booking_in_edit_mode_for_unpaid_direct_booking',
                not_raises(Exception),
            ),
            ('invalid_space_id', pytest.raises(NotFoundError)),
        ],
    )
    async def test_created_space_booking(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        test_case_space_type_map = {
            'booking_request': SpaceBookingTypes.MANUAL.value,
        }
        mocked_aiohttp_request['account'] = account_protocol.account

        store = CreatedSpaceBooking()

        # get space ID
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            where   s.is_active is true
            and     s.space_booking_type = $1::spacebookingtypes
            order by random()
            limit   1;
            """,
            test_case_space_type_map.get(
                test_case, SpaceBookingTypes.DIRECT.value
            ),
        )
        assert space_id

        if test_case == 'prospect_space':
            await conn.execute(
                """
                update  "space" s
                set     is_prospect = true
                where   s.space_id = $1;
                """,
                space_id,
            )

        # get space configuration
        configuration = await conn.fetchrow(
            """
            select  sc.configuration_id, sc.max_guests
            from    space_configuration sc
            join    "space" s on sc.space_id = s.space_id
            where   sc.is_default is true
            and     s.space_id = $1;
            """,
            space_id,
        )
        assert configuration
        configuration_id = configuration['configuration_id']
        max_guests = configuration['max_guests']

        # get space service ID
        service_id = await conn.fetchval(
            """
            select  ss.system_service_id
            from    system_service ss
            join    venue_service vs on ss.system_service_id = vs.system_service_id
            join    venue v on vs.venue_id = v.venue_id
            join    "space" s on v.venue_id = s.venue_id
            where   s.space_id = $1
            order by random()
            limit   1;
            """,
            space_id,
        )
        assert service_id

        booking_calculation_protocol = (
            await self._get_booking_calculation_protocol(
                db_protocol_rollback,
                space_id,
                configuration_id,
                max_guests,
                service_id,
                mocked_aiohttp_request,
                test_case,
            )
        )
        store.input(booking_calculation_protocol)
        assert not store.is_active()

        extracted_booking_edit_mode_protocol = (
            await self._get_extracted_booking_edit_mode_protocol(
                conn, test_case
            )
        )
        store.input(extracted_booking_edit_mode_protocol)
        assert not store.is_active()
        origin_id = (
            extracted_booking_edit_mode_protocol.booking_edit_mode.booking_id
            if extracted_booking_edit_mode_protocol.booking_edit_mode
            else None
        )

        if test_case == 'booking_in_edit_mode_again':
            await conn.execute(
                """
                update  booking b
                set     origin_id = (
                            select  b2.booking_id
                            from    booking b2
                            where   b2.booking_id <> b.booking_id
                            and     b2.booking_status = 'PENDING'::bookingstatuses
                            order by random()
                            limit   1
                        )
                where   b.booking_id = $1
                """,
                origin_id,
            )

        force_cancel_protocol = BookingProtocol(booking=None)
        store.input(force_cancel_protocol)
        assert not store.is_active()

        booking_type_protocol = BookingTypeProtocol(
            booking_type=BookingTypes.REQUEST
            if test_case
            in (
                'booking_request',
                'booking_in_edit_mode',
                'booking_in_edit_mode_again',
            )
            else BookingTypes.DIRECT
        )
        store.input(booking_type_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        deleted_calendar_events_protocol = CalendarEventsProtocol(
            calendar_events=[]
        )
        store.input(deleted_calendar_events_protocol)
        assert not store.is_active()

        extracted_booking_fields_protocol = (
            self._get_extracted_booking_fields_protocol(test_case)
        )
        store.input(extracted_booking_fields_protocol)
        assert not store.is_active()

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=999999 if test_case == 'invalid_space_id' else space_id
        )
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        space_id = extracted_space_id_protocol.space_id

        # get the reservation time value
        reservation_time = await conn.fetchval(
            '''
            select host_approval_th * 60 from "space" where space_id = $1;
            ''',
            space_id,
        )

        valid_book_before_rules_protocol = (
            self._get_valid_book_before_rules_protocol()
        )
        store.input(valid_book_before_rules_protocol)
        assert not store.is_active()

        valid_booking_limit_protocol = self._get_valid_booking_limit_protocol()
        store.input(valid_booking_limit_protocol)
        assert not store.is_active()

        valid_booking_slots_protocol = self._get_valid_booking_slots_protocol()
        store.input(valid_booking_slots_protocol)
        assert not store.is_active()

        valid_inventory_limits_protocol = (
            self._get_valid_inventory_limits_protocol()
        )
        store.input(valid_inventory_limits_protocol)
        assert not store.is_active()

        valid_space_activity_protocol = (
            self._get_valid_space_activity_protocol()
        )
        store.input(valid_space_activity_protocol)
        assert not store.is_active()

        valid_venue_working_time_protocol = (
            self._get_valid_venue_working_time_protocol()
        )
        store.input(valid_venue_working_time_protocol)
        assert not store.is_active()

        valid_attendees_protocol = ValidAttendeesProtocol(is_valid=True)
        store.input(valid_attendees_protocol)
        assert not store.is_active()

        valid_mandatory_services_protocol = ValidMandatoryServicesProtocol(
            is_valid=True
        )
        store.input(valid_mandatory_services_protocol)
        assert not store.is_active()

        coupon_protocol = CouponProtocol(coupon=None)
        store.input(coupon_protocol)
        assert store.is_active()

        with expected_error:
            test_case_booking_type_map = {
                'booking_request': BookingTypes.REQUEST.value,
                'booking_in_edit_mode': BookingTypes.REQUEST.value,
                'booking_in_edit_mode_again': BookingTypes.REQUEST.value,
            }

            result = await store.output()
            assert isinstance(result, BookingProtocol)
            booking = result.booking
            assert booking

            assert booking.booking_id
            assert booking.attendees
            assert booking.booking_status == BookingStatusTypes.DRAFT.value
            assert booking.booking_type == test_case_booking_type_map.get(
                test_case, BookingTypes.DIRECT.value
            )
            assert bool(booking.is_on_change_mode) == (
                test_case
                in ('booking_in_edit_mode', 'booking_in_edit_mode_again')
            )

            # check the reservation time is set correctly
            # TODO: Not needed until offers are implemented
            # if booking.booking_type == BookingTypes.OFFER:
            #     # for offer it is set from the input
            #     assert booking.reservation_time == OFFER_VALIDITY_TIME
            if test_case in (
                'direct_booking',
                'prospect_space',
                'booking_in_edit_mode',
                'booking_in_edit_mode_again',
                'booking_in_edit_mode_for_unpaid_direct_booking',
            ):
                # default reservation time when there is more than 1 day before the vent start
                assert (
                    booking.reservation_time
                    == settings.RESERVATION_DEFAULT_TIME
                )
            elif test_case == 'direct_booking_short_reservation_time':
                # if there is less than 3 days before the event start, the reservation time is the number of minutes
                # before the event start
                assert (
                    booking.reservation_time
                    != settings.RESERVATION_DEFAULT_TIME
                )
                assert (
                    booking.reservation_time
                    < settings.RESERVATION_DEFAULT_TIME
                )
            else:
                # for booking request it is set from the host approval value
                assert booking.reservation_time == reservation_time

            # check the dispute flag is false by default
            assert not booking.is_on_dispute

            # check booking_meta's `is_prospect_booking` value
            assert booking.booking_meta.is_prospect_booking == (
                test_case == 'prospect_space'
            )

            assert bool(booking.origin_id) == (
                test_case
                in (
                    'booking_in_edit_mode',
                    'booking_in_edit_mode_again',
                    'booking_in_edit_mode_for_unpaid_direct_booking',
                )
            )

            if test_case == 'booking_in_edit_mode_again':
                # previous change request should be in the pending state and not cancelled
                previous_change_request = await conn.fetchrow(
                    """
                    select  b.booking_status
                    ,       b.is_deleted
                    ,       b.is_on_change_mode
                    ,       o.order_state
                    ,       o.order_status
                    ,       b.origin_id
                    from    booking b
                    join    "order" o on b.booking_id = o.booking_id
                    where   b.booking_id = $1;
                    """,
                    origin_id,
                )
                assert previous_change_request
                assert (
                    previous_change_request['booking_status']
                    != BookingStatusTypes.CANCELLED.value
                )
                assert (
                    previous_change_request['order_status']
                    != OrderStatusTypes.CANCELLED.value
                )
                assert (
                    previous_change_request['order_state']
                    != OrderStateTypes.CLOSED_BY_CUSTOMER.value
                )
                assert not previous_change_request['is_deleted']
                assert not previous_change_request['is_on_change_mode']
                assert previous_change_request['origin_id']
