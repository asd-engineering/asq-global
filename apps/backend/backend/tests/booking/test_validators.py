"""
backend.tests.booking.test_validators
"""

import enum
import random
from datetime import datetime, timedelta

import pytest
import pytz
from aiohttp.test_utils import make_mocked_request
from buildpg import V

from backend.apps.account.models import AccountModel
from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingFieldsProtocol,
    ExtractedBookingEditModeProtocol,
)
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.types import BookingTypes, BookingStatusTypes

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.booking.validators.allowed_cancellation import (
    AllowedCancellation,
)
from backend.apps.booking.validators.allowed_declining import (
    AllowedBookingRequestDeclining,
)
from backend.apps.booking.validators.allowed_dispute_opening import (
    AllowedDisputeOpening,
)
from backend.apps.booking.validators.allowed_free_booking import (
    AllowedFreeBooking,
)
from backend.apps.booking.validators.allowed_refunding import AllowedRefunding
from backend.apps.booking.validators.completed_created_space_booking import (
    CompletedCreatedSpaceBooking,
)
from backend.apps.booking.validators.completed_created_venue_booking import (
    CompletedCreatedVenueBooking,
)
from backend.apps.booking.validators.models import (
    BookingInputModel,
    BookingEditModeModel,
)
from backend.apps.booking.validators.protocols import (
    CompletedCreatedSpaceBookingProtocol,
    ValidSpaceAvailabilityProtocol,
    ValidBookBeforeRulesProtocol,
    ValidVenueWorkingTimeProtocol,
    ValidBookingLimitProtocol,
    ValidBookingSlotsProtocol,
    ValidInventoryLimitsProtocol,
    AllowedDisputeOpeningProtocol,
    CompletedCreatedVenueBookingProtocol,
    ValidSpaceActivityProtocol,
    AllowedRefundingProtocol,
    RefundPreparationProtocol,
    AllowedCancellationProtocol,
    AllowedFreeBookingProtocol,
    ValidAttendeesProtocol,
    ValidMandatoryServicesProtocol,
    AllowedBookingDecliningProtocol,
)
from backend.apps.booking.validators.booking_rules_validation import (
    BookBeforeValidator,
    BookingLimitValidator,
    SpaceBookingSlotsValidator,
    VenueBookingSlotsValidator,
    SpaceAvailabilityValidator,
    VenueWorkingTimeBySpaceIdValidator,
    VenueWorkingTimeByVenueIdValidator,
    InventoryLimitsValidator,
    SpaceActivityValidator,
    AttendeesValidator,
    MandatoryServicesValidator,
)
from backend.apps.booking.validators.refund_preparation import (
    RefundPreparation,
    ChangeRequestRefundPreparation,
)
from backend.apps.booking_account.stores.protocols import (
    BookingAccountProtocol,
)
from backend.apps.coupon.models import CouponModel
from backend.apps.inventory.models import SpaceServiceBalanceModel
from backend.apps.inventory.stores.protocols import SpaceServiceBalanceProtocol
from backend.apps.invoice.models import InvoiceModel
from backend.apps.invoice.stores.protocols import InvoiceProtocol
from backend.apps.invoice.types import InvoiceTypes
from backend.apps.order.models import OrderModel
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order.stores.specific_order import SpecificOrderByBookingId
from backend.apps.order.types import OrderStateTypes, OrderStatusTypes
from backend.apps.order_item.models import OrderItemModel
from backend.apps.order_item.stores.protocols import (
    OrderItemsProtocol,
)
from backend.apps.order_item.extractors.protocols import (
    ExtractedOrderItemFieldsProtocol,
)
from backend.apps.order_item.types import OrderItemTypes
from backend.apps.order_item.validators.models import OrderItemInputModel
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.tests.conftest import not_raises
from backend.utils.exceptions import ConflictStateError
from backend.utils.requests_mocks import MOCKED_ZAPIER_RESPONSE


BOOKING_ID = 1
WEEK = 50
MONTH = 1
BOOKING_START = datetime.now() + timedelta(days=5)
BOOKING_END = BOOKING_START + timedelta(hours=4)
VALID_SPACE_BOOKING_FIELDS = {
    'space_id': 1,
    'space_configuration_id': 1,
    'booking_start': None,
    'booking_end': None,
    'attendees': 2,
}
VALID_VENUE_BOOKING_FIELDS = {
    'venue_id': 1,
    'booking_start': None,
    'booking_end': None,
    'offer_validity_time': 30,
    'attendees': 20,
}


class SpaceBookingSlotsCases(enum.Enum):
    NO_BOUNDARY_VIOLATIONS = 0
    LEFT_BOUNDARY_VIOLATED = 1
    RIGHT_BOUNDARY_VIOLATED = 2
    LEFT_BOUNDARY_BACK_TO_BACK_BOOKING = 3
    RIGHT_BOUNDARY_BACK_TO_BACK_BOOKING = 4
    CHANGE_REQUEST_MODE = 5


@pytest.mark.asyncio
class TestValidSpaceBookingSlots:
    @staticmethod
    async def _get_space_with_bookings_and_configurations(conn, test_case):
        # get space ID for space which has at least one active booking
        space_with_bookings = await conn.fetchrow(
            """
            select   b.space_id
            ,        b.booking_id
            ,        b.slot_start at time zone 'Europe/Amsterdam' as booking_start
            ,        b.slot_end at time zone 'Europe/Amsterdam' as booking_end
            from     booking b
            join     "space" s on b.space_id = s.space_id
            join     space_configuration sc on sc.space_id = s.space_id
            join     venue v on s.venue_id = v.venue_id
            where    b.booking_status = 'PAID'::bookingstatuses
            order by random()
            limit    1;
            """
        )
        assert space_with_bookings

        space_id = space_with_bookings.get('space_id')
        assert space_id
        booking_id = space_with_bookings.get('booking_id')
        assert booking_id
        booking_start = space_with_bookings.get('booking_start')
        assert booking_start
        booking_end = space_with_bookings.get('booking_end')
        assert booking_end

        if test_case == SpaceBookingSlotsCases.LEFT_BOUNDARY_VIOLATED:
            # set an offset minus 2 hours from existing booking start
            new_booking_start = booking_start - timedelta(minutes=120)
            # set an offset plus 30 minutes to existing booking start
            # (so it is overlapped now)
            new_booking_end = booking_start + timedelta(minutes=30)
        elif test_case == SpaceBookingSlotsCases.RIGHT_BOUNDARY_VIOLATED:
            # set an offset minus 30 minutes from existing booking end
            # (so it is overlapped now)
            new_booking_start = booking_end - timedelta(minutes=30)
            # set an offset plus 2 hours to existing booking end
            new_booking_end = booking_end + timedelta(minutes=120)
        elif (
            test_case
            == SpaceBookingSlotsCases.LEFT_BOUNDARY_BACK_TO_BACK_BOOKING
        ):
            # set new booking start the same as existing booking end (back-2-back)
            new_booking_start = booking_end
            # set an offset plus 2 hours to existing booking end
            new_booking_end = booking_end + timedelta(minutes=120)
        elif (
            test_case
            == SpaceBookingSlotsCases.RIGHT_BOUNDARY_BACK_TO_BACK_BOOKING
        ):
            # set an offset minus 2 hours from existing booking start
            new_booking_start = booking_start - timedelta(minutes=120)
            # set new booking end the same as existing booking start (back-2-back)
            new_booking_end = booking_start
        else:
            # ValidSpaceBookingSlotsCases.NO_BOUNDARY_VIOLATIONS:
            # get space ID for space without any bookings
            space_id = await conn.fetchval(
                """
                    select      s.space_id
                    from        "space" s
                    join        space_configuration sc on s.space_id = sc.space_id
                    left join   booking b on s.space_id = b.space_id
                    where       b.space_id is null
                    order by    random()
                    limit       1;
                    """
            )
            assert space_id
            new_booking_start = datetime.now().replace(hour=10, minute=0)
            new_booking_end = booking_start + timedelta(hours=1)

        return space_id, booking_id, new_booking_start, new_booking_end

    @staticmethod
    async def _get_extracted_booking_fields_protocol(
        conn, space_id, booking_start, booking_end
    ):
        space_configuration = await conn.fetchrow(
            """
            select * from space_configuration where space_id = $1;
            """,
            space_id,
        )
        assert space_configuration

        fields = VALID_SPACE_BOOKING_FIELDS.copy()
        fields['space_id'] = space_id

        configuration_id = space_configuration.get('configuration_id')
        assert configuration_id
        min_guests = space_configuration.get('min_guests')
        assert min_guests
        fields['space_configuration_id'] = configuration_id
        fields['attendees'] = min_guests
        fields['booking_start'] = f'{booking_start:%Y-%m-%d %H:%M}'
        fields['booking_end'] = f'{booking_end:%Y-%m-%d %H:%M}'
        return ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel.model_validate(fields)
        )

    @staticmethod
    def _get_extracted_booking_edit_mode_protocol(test_case, booking_id):
        booking_edit_mode = None

        if test_case == SpaceBookingSlotsCases.CHANGE_REQUEST_MODE:
            booking_edit_mode = BookingEditModeModel.model_validate(
                {
                    'booking_id': booking_id,
                }
            )

        return ExtractedBookingEditModeProtocol(
            booking_edit_mode=booking_edit_mode
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            # Slots are valid, no overlaps - validator is passed
            (
                SpaceBookingSlotsCases.NO_BOUNDARY_VIOLATIONS,
                not_raises(Exception),
            ),
            # Left boundary (booking start) is violated - validator is failed
            (
                SpaceBookingSlotsCases.LEFT_BOUNDARY_VIOLATED,
                pytest.raises(ConflictStateError),
            ),
            # Right boundary (booking end) is violated - validator is failed
            (
                SpaceBookingSlotsCases.RIGHT_BOUNDARY_VIOLATED,
                pytest.raises(ConflictStateError),
            ),
            # Back-to-back left boundary - validator is passed
            (
                SpaceBookingSlotsCases.LEFT_BOUNDARY_BACK_TO_BACK_BOOKING,
                not_raises(Exception),
            ),
            # Back-to-back right boundary - validator is passed
            (
                SpaceBookingSlotsCases.RIGHT_BOUNDARY_BACK_TO_BACK_BOOKING,
                not_raises(Exception),
            ),
            # Change request mode enabled, original booking is not counted
            (
                SpaceBookingSlotsCases.CHANGE_REQUEST_MODE,
                not_raises(Exception),
            ),
        ],
    )
    async def test_valid_space_booking_timeslots(
        self, db_protocol_rollback, test_case, expected_error
    ):
        conn = db_protocol_rollback.connection

        validator = SpaceBookingSlotsValidator()

        (
            space_id,
            booking_id,
            booking_start,
            booking_end,
        ) = await self._get_space_with_bookings_and_configurations(
            conn, test_case
        )

        # delete all space bookings except the selected one
        await conn.execute(
            """
            delete from booking where booking_id != $1 and space_id = $2;
            """,
            booking_id,
            space_id,
        )

        extracted_booking_edit_mode_protocol = (
            self._get_extracted_booking_edit_mode_protocol(
                test_case, booking_id
            )
        )
        validator.input(extracted_booking_edit_mode_protocol)
        assert not validator.is_active()

        extracted_booking_fields_protocol = (
            await self._get_extracted_booking_fields_protocol(
                conn, space_id, booking_start, booking_end
            )
        )
        validator.input(extracted_booking_fields_protocol)
        assert not validator.is_active()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        validator.input(extracted_space_id_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, ValidBookingSlotsProtocol)
            assert result.is_valid


@pytest.mark.asyncio
class TestValidVenueBookingSlots:
    @staticmethod
    async def _get_venue_with_bookings(conn, test_case):
        # get venue ID for venue which has at least one active booking
        venue_with_bookings = await conn.fetchrow(
            """
            select   b.venue_id
            ,        b.booking_start at time zone 'Europe/Amsterdam' as booking_start
            ,        b.booking_end at time zone 'Europe/Amsterdam' as booking_end
            ,        b.booking_id
            from     booking b
            join     venue v on b.venue_id = v.venue_id
            where    b.booking_status in ('PAID', 'PENDING')
            order by random()
            limit    1;
            """
        )
        assert venue_with_bookings
        venue_id = venue_with_bookings.get('venue_id')
        booking_id = venue_with_bookings.get('booking_id')
        assert venue_id
        booking_start = venue_with_bookings.get('booking_start')
        assert booking_start
        # set an offset of 30 minutes to the existing booking start slot
        booking_start = booking_start + timedelta(minutes=30)
        booking_end = venue_with_bookings.get('booking_end')
        assert booking_end
        # set an offset of 30 minutes to the existing booking end slot
        booking_end = booking_end + timedelta(minutes=30)

        if test_case == 'slots_are_free':
            booking_start = datetime.now().replace(hour=10, minute=0)
            booking_end = booking_start + timedelta(hours=1)
        return venue_id, booking_start, booking_end, booking_id

    @staticmethod
    def _get_extracted_booking_fields_protocol(
        venue_id, booking_start, booking_end
    ):
        fields = VALID_VENUE_BOOKING_FIELDS.copy()
        fields['venue_id'] = venue_id
        fields['booking_start'] = f'{booking_start:%Y-%m-%d %H:%M}'
        fields['booking_end'] = f'{booking_end:%Y-%m-%d %H:%M}'
        return ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel.model_validate(fields)
        )

    @staticmethod
    def _get_extracted_booking_edit_mode_protocol(test_case, booking_id):
        booking_edit_mode = None

        if test_case == 'has_reservation_in_edit_mode':
            booking_edit_mode = BookingEditModeModel.model_validate(
                {
                    'booking_id': booking_id,
                }
            )

        return ExtractedBookingEditModeProtocol(
            booking_edit_mode=booking_edit_mode
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('slots_are_free', not_raises(Exception)),
            ('has_reservation', pytest.raises(ConflictStateError)),
            ('has_reservation_in_edit_mode', not_raises(Exception)),
        ],
    )
    async def test_valid_venue_booking_timeslots(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        validator = VenueBookingSlotsValidator()

        (
            venue_id,
            booking_start,
            booking_end,
            booking_id,
        ) = await self._get_venue_with_bookings(conn, test_case)

        extracted_booking_fields_protocol = (
            self._get_extracted_booking_fields_protocol(
                venue_id, booking_start, booking_end
            )
        )
        validator.input(extracted_booking_fields_protocol)
        assert not validator.is_active()

        extracted_booking_edit_mode_protocol = (
            self._get_extracted_booking_edit_mode_protocol(
                test_case, booking_id
            )
        )
        validator.input(extracted_booking_edit_mode_protocol)
        assert not validator.is_active()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        validator.input(extracted_venue_id_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, ValidBookingSlotsProtocol)
            assert result.is_valid


class ValidSpaceAttendeesCases(enum.Enum):
    MIN_THRESHOLD_VIOLATED = 0
    MAX_THRESHOLD_VIOLATED = 1
    ALL_VALID = 2
    NO_CONFIGURATION_ITEM = 3


@pytest.mark.asyncio
class TestBookingLimitValidator:
    @staticmethod
    async def _get_space(conn):
        space = await conn.fetchrow(
            """
            select  s.space_id, b.booking_id, b.booking_start, b.booking_end
            from    "space" s
            join    booking b on s.space_id = b.space_id
            where   b.booking_status in ('PENDING', 'PAID')
            order by random()
            limit   1;
            """
        )
        assert space
        return space

    @staticmethod
    def _extracted_booking_fields_protocol_valid_slot(
        space_id, booking_start, booking_end
    ):
        # booking_start = datetime.now()
        # booking_end = datetime.now() + timedelta(hours=1)
        #
        # if test_case != 'valid_booking_limit':
        #     # get booking date
        #     start = await conn.fetchval(
        #         """
        #         select  booking_start
        #         from    booking
        #         where   space_id = $1
        #         and     booking_status in ('PENDING', 'PAID', 'DRAFT');
        #         """,
        #         space_id,
        #     )
        #     assert start
        #     booking_start = start

        booking_fields = {
            'space_id': space_id,
            'booking_start': f'{booking_start:%Y-%m-%d %H:%M}',
            'booking_end': f'{booking_end:%Y-%m-%d %H:%M}',
            'attendees': 20,
        }
        return ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel.model_validate(booking_fields)
        )

    @staticmethod
    def _get_extracted_booking_edit_mode_protocol(test_case, booking_id):
        booking_edit_mode = None

        if test_case == 'booking_limit_is_matched_in_edit_mode':
            booking_edit_mode = BookingEditModeModel.model_validate(
                {
                    'booking_id': booking_id,
                }
            )

        return ExtractedBookingEditModeProtocol(
            booking_edit_mode=booking_edit_mode
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_booking_limit', not_raises(Exception)),
            ('space_booking_limit_is_0', not_raises(Exception)),
            ('booking_limit_is_matched', pytest.raises(ConflictStateError)),
            ('booking_limit_is_matched_in_edit_mode', not_raises(Exception)),
            ('draft_booking_ignored', not_raises(Exception)),
        ],
    )
    async def test_valid_booking_limit(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        validator = BookingLimitValidator()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        space = await self._get_space(conn)
        space_id = space['space_id']
        active_booking_id = space['booking_id']
        active_booking_start = space['booking_start']
        active_booking_end = space['booking_end']
        assert space_id
        assert active_booking_id
        assert active_booking_start
        assert active_booking_end

        # delete all bookings except the selected one
        await conn.execute(
            """
            delete from booking
            where   space_id = $1
            and     booking_id != $2;
            """,
            space_id,
            active_booking_id,
        )

        booking_limit = None
        if test_case == 'valid_booking_limit':
            booking_limit = 2
        elif test_case == 'space_booking_limit_is_0':
            booking_limit = 0
        else:
            booking_limit = 1

        assert booking_limit is not None

        # modify space booking limit
        await conn.execute(
            """
            update  "space" s
            set     booking_limit = $1::int
            where   space_id = $2::int;
            """,
            booking_limit,
            space_id,
        )

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        validator.input(extracted_space_id_protocol)
        assert not validator.is_active()

        extracted_booking_edit_mode_protocol = (
            self._get_extracted_booking_edit_mode_protocol(
                test_case, active_booking_id
            )
        )
        validator.input(extracted_booking_edit_mode_protocol)
        assert not validator.is_active()

        if test_case == 'draft_booking_ignored':
            await conn.execute(
                """
                update  booking b
                set     booking_status = 'DRAFT'::bookingstatuses
                where   b.space_id = $1::int
                and     b.booking_id = $2::int;
                """,
                space_id,
                active_booking_id,
            )

        extracted_booking_fields_protocol = (
            self._extracted_booking_fields_protocol_valid_slot(
                space_id, active_booking_start, active_booking_end
            )
        )
        validator.input(extracted_booking_fields_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, ValidBookingLimitProtocol)
            assert result.is_valid


@pytest.mark.asyncio
class TestMandatoryServicesValidator:
    @staticmethod
    async def _get_extracted_space_id_protocol(conn):
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    venue_service vs on v.venue_id = vs.venue_id
            order   by random()
            limit   1;
            """
        )
        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @staticmethod
    async def _get_extracted_order_item_fields_protocol(
        conn, test_case, space_id
    ):
        venue_services = await conn.fetch(
            """
            select  vs.system_service_id
            ,       v.venue_id
            from    venue_service vs
            join    venue v on vs.venue_id = v.venue_id
            join    "space" s on v.venue_id = s.venue_id
            join    system_service ss on vs.system_service_id = ss.system_service_id
            where   s.space_id = $1;
            """,
            space_id,
        )
        assert venue_services
        venue_id = venue_services[0]['venue_id']

        if test_case == 'no_services_selected':
            fields = []
        else:
            # make all venue services mandatory
            await conn.execute(
                """
                update  venue_service vs
                set     is_mandatory = true
                ,       is_enabled = true
                from    venue v
                where   vs.venue_id = v.venue_id
                and     v.venue_id = $1;
                """,
                venue_id,
            )

            if (
                test_case
                == 'enabled_mandatory_service_selected_and_disabled_mandatory_service_is_not'
            ):
                # make one of the services disabled for future bookings
                await conn.execute(
                    """
                    update  venue_service vs
                    set     is_enabled = false
                    where   vs.venue_id = $1
                    and     vs.system_service_id = $2;
                    """,
                    venue_id,
                    venue_services[0]['system_service_id'],
                )

            fields = [
                OrderItemInputModel.model_validate(
                    {
                        'reference_id': service['system_service_id'],
                        'order_item_type': OrderItemTypes.SERVICE,
                        'quantity': 1,
                    }
                )
                for service in venue_services
            ]

            if test_case == 'not_all_mandatory_services_selected':
                # remove one service from the list
                fields.pop()
            elif test_case == 'no_mandatory_services_selected':
                # remove all services from the list
                fields = []

        return ExtractedOrderItemFieldsProtocol(order_item_fields=fields)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('all_mandatory_services_selected', not_raises(Exception)),
            (
                'enabled_mandatory_service_selected_and_disabled_mandatory_service_is_not',
                not_raises(Exception),
            ),
            ('no_services_selected', not_raises(Exception)),
            (
                'not_all_mandatory_services_selected',
                pytest.raises(ConflictStateError),
            ),
            (
                'no_mandatory_services_selected',
                pytest.raises(ConflictStateError),
            ),
        ],
    )
    async def test_mandatory_services_validator(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        validator = MandatoryServicesValidator()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn)
        )
        validator.input(extracted_space_id_protocol)
        assert not validator.is_active()
        space_id = extracted_space_id_protocol.space_id

        extracted_order_item_fields_protocol = (
            await self._get_extracted_order_item_fields_protocol(
                conn, test_case, space_id
            )
        )
        validator.input(extracted_order_item_fields_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, ValidMandatoryServicesProtocol)
            assert result.is_valid


@pytest.mark.asyncio
class TestBookingAttendeesValidator:
    @staticmethod
    async def _get_extracted_space_id_protocol(conn):
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    space_configuration sc on s.space_id = sc.space_id
            order by random()
            limit 1;
            """
        )
        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @staticmethod
    def _get_extracted_order_item_fields_protocol(test_case, configuration_id):
        fields = [
            OrderItemInputModel.model_validate(
                {
                    'reference_id': configuration_id,
                    'order_item_type': OrderItemTypes.CONFIGURATION,
                    'quantity': 1,
                }
            )
        ]

        if test_case == 'no_configuration_order_item_provided':
            fields = []
        elif test_case == 'wrong_configuration_id_provided':
            fields[0].reference_id = 999
        return ExtractedOrderItemFieldsProtocol(order_item_fields=fields)

    @staticmethod
    def _extracted_booking_fields_protocol(
        space_id, test_case, max_configuration_guests
    ):
        booking_start = datetime.now()
        booking_end = datetime.now() + timedelta(hours=1)

        requested_attendees = random.randint(1, max_configuration_guests)

        booking_fields = {
            'space_id': space_id,
            'booking_start': f'{booking_start:%Y-%m-%d %H:%M}',
            'booking_end': f'{booking_end:%Y-%m-%d %H:%M}',
            'attendees': requested_attendees,
        }

        if test_case == 'provided_attendees_number_is_higher_than_max_allowed':
            booking_fields['attendees'] = max_configuration_guests + 1
        return ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel.model_validate(booking_fields)
        )

    @staticmethod
    async def _get_space_configuration(conn, space_id):
        space_configuration = await conn.fetchrow(
            """
            select  sc.max_guests,
                    sc.configuration_id
            from    space_configuration sc
            where   sc.space_id = $1
            and     sc.is_default = true;
            """,
            space_id,
        )
        assert space_configuration
        return space_configuration

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_attendees_number', not_raises(Exception)),
            ('no_configuration_order_item_provided', not_raises(Exception)),
            (
                'provided_attendees_number_is_higher_than_max_allowed',
                pytest.raises(ConflictStateError),
            ),
            (
                'wrong_configuration_id_provided',
                pytest.raises(ConflictStateError),
            ),
        ],
    )
    async def test_attendees_validator(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        validator = AttendeesValidator()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn)
        )
        validator.input(extracted_space_id_protocol)
        assert not validator.is_active()
        space_id = extracted_space_id_protocol.space_id

        space_configuration = await self._get_space_configuration(
            conn, space_id
        )
        max_configuration_guests = space_configuration['max_guests']
        configuration_id = space_configuration['configuration_id']

        extracted_booking_fields_protocol = (
            self._extracted_booking_fields_protocol(
                space_id, test_case, max_configuration_guests
            )
        )
        validator.input(extracted_booking_fields_protocol)
        assert not validator.is_active()

        extracted_order_item_fields_protocol = (
            self._get_extracted_order_item_fields_protocol(
                test_case, configuration_id
            )
        )
        validator.input(extracted_order_item_fields_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, ValidAttendeesProtocol)
            assert bool(result.is_valid) == (
                test_case == 'valid_attendees_number'
            )


@pytest.mark.asyncio
class TestSpaceActivityValidator:
    @staticmethod
    async def _get_extracted_space_id_protocol(conn, is_active, is_fake):
        if is_active:
            where = V('s.is_active') == V('true')
        else:
            where = V('s.is_active') == V('false')

        space_id = (
            999999
            if is_fake
            else await conn.fetchval_b(
                """
                select		s.space_id
                from        "space" s
                where 		:where
                order by 	random()
                limit       1;
            """,
                where=where,
            )
        )

        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @pytest.mark.parametrize(
        'is_active,is_fake,expected_error',
        [
            # Space is active
            (True, False, not_raises(Exception)),
            # Space is not active
            (False, False, pytest.raises(ConflictStateError)),
            # Space ID is not valid
            (True, True, pytest.raises(ConflictStateError)),
        ],
    )
    async def test_space_activity_validator(
        self, db_protocol_rollback, is_active, is_fake, expected_error
    ):
        conn = db_protocol_rollback.connection

        validator = SpaceActivityValidator()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        extracted_account_id_protocol = ExtractedAccountIdProtocol(
            account_id=None
        )
        validator.input(extracted_account_id_protocol)
        assert not validator.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(
                conn, is_active, is_fake
            )
        )
        validator.input(extracted_space_id_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, ValidSpaceActivityProtocol)
            assert result.is_allowed == is_active


@pytest.mark.asyncio
class TestValidVenueWorkingTimeByVenueId:
    _fields = {
        'booking_start': f'{BOOKING_START:%Y-%m-%d %H:%M}',
        'booking_end': f'{BOOKING_END:%Y-%m-%d %H:%M}',
        'offer_validity_time': 30,
        'attendees': 20,
    }

    @staticmethod
    async def _get_valid_venue_id(db_protocol_rollback):
        """
        Fetch the ID of the venue which has at least one booking
        """
        conn = db_protocol_rollback.connection
        venue_id = await conn.fetchval(
            """
            select   b.venue_id
            from     booking b
            join     venue v using(venue_id)
            join     working_time wt using(venue_id)
            order by random()
            limit    1;
            """
        )
        assert venue_id
        return venue_id

    async def _get_valid_booking_fields_protocol(
        self, db_protocol_rollback, venue_id, is_fake=False
    ):
        conn = db_protocol_rollback.connection
        schedule = await conn.fetch(
            """
            select  wt.week_day
            ,       wt.open_time
            ,       wt.close_time
            from    working_time wt
            where   wt.venue_id = $1;
            """,
            venue_id,
        )
        assert schedule
        assert isinstance(schedule, list)

        schedule_days = [i.get('week_day') for i in schedule]
        max_opening_time = max(i.get('open_time') for i in schedule)
        min_opening_time = min(i.get('open_time') for i in schedule)

        fields = self._fields.copy()
        fields['venue_id'] = venue_id
        now = datetime.now(tz=pytz.UTC)
        while now.weekday() + 1 not in schedule_days:
            now += timedelta(days=1)

        assert now.weekday() + 1 in schedule_days

        if not is_fake:
            valid_opening_hour = max_opening_time // 60 + 1
            start = (now + timedelta(days=7)).replace(hour=valid_opening_hour)
        else:
            invalid_opening_hour = min_opening_time // 60 - 1
            start = (now + timedelta(days=7)).replace(
                hour=invalid_opening_hour
            )
        end = start + timedelta(hours=1)
        fields['booking_start'] = f'{start:%Y-%m-%d %H:%M}'
        fields['booking_end'] = f'{end:%Y-%m-%d %H:%M}'
        return ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel.model_validate(fields)
        )

    @pytest.mark.parametrize(
        'is_fake,expected_error',
        [
            # Valid fields
            (False, not_raises(ConflictStateError)),
            # Invalid fields -- opening hours are invalid
            (True, pytest.raises(ConflictStateError)),
        ],
    )
    async def test_valid_venue_working_time_by_venue_id(
        self,
        db_protocol_rollback,
        is_fake,
        expected_error,
    ):
        validator = VenueWorkingTimeByVenueIdValidator()

        venue_id = await self._get_valid_venue_id(db_protocol_rollback)
        validator.input(ExtractedVenueIdProtocol(venue_id=venue_id))
        assert not validator.is_active()

        booking_fields_protocol = (
            await self._get_valid_booking_fields_protocol(
                db_protocol_rollback, venue_id, is_fake
            )
        )
        validator.input(booking_fields_protocol)
        assert not validator.is_active()

        validator.input(db_protocol_rollback)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, ValidVenueWorkingTimeProtocol)
            assert result.is_valid


class VenueWorkingTimeBySpaceIdValidatorTestCase(enum.Enum):
    VALID_WORKING_TIME = enum.auto()
    BOOK_WHOLE_DAY = enum.auto()
    OPEN_TIME_VIOLATED = enum.auto()
    CLOSING_TIME_VIOLATED = enum.auto()
    BOTH_BOUNDARIES_VIOLATED = enum.auto()
    NOT_WORKING_DAY_BUT_HAS_OPENED_SLOT = enum.auto()


@pytest.mark.asyncio
class TestValidVenueWorkingTimeBySpaceId:
    _fields = {
        'space_configuration_id': 1,
        'booking_start': f'{BOOKING_START:%Y-%m-%d %H:%M}',
        'booking_end': f'{BOOKING_END:%Y-%m-%d %H:%M}',
        'attendees': 2,
        'offer_validity_time': 30,
    }

    @staticmethod
    async def _get_space_id(conn, venue_id):
        space_id = await conn.fetchval(
            """
            select   s.space_id
            from     "space" s
            where    s.venue_id = $1
            order by random()
            limit    1;
            """,
            venue_id,
        )
        assert space_id
        return space_id

    def _get_valid_booking_fields_protocol(
        self, test_case, opening_time, closing_time
    ):
        fields = self._fields.copy()
        monday = datetime.now()

        # get next Monday
        while monday.isoweekday() != 1:
            monday += timedelta(days=1)

        if (
            test_case
            == VenueWorkingTimeBySpaceIdValidatorTestCase.VALID_WORKING_TIME
        ):
            start = monday.replace(hour=opening_time // 60 + 1, minute=0)
            end = monday.replace(hour=closing_time // 60 - 1, minute=0)
            fields['booking_start'] = f'{start:%Y-%m-%d %H:%M}'
            fields['booking_end'] = f'{end:%Y-%m-%d %H:%M}'
        elif (
            test_case
            == VenueWorkingTimeBySpaceIdValidatorTestCase.NOT_WORKING_DAY_BUT_HAS_OPENED_SLOT
        ):
            start = monday.replace(hour=10, minute=0)
            end = monday.replace(hour=12, minute=0)
            fields['booking_start'] = f'{start:%Y-%m-%d %H:%M}'
            fields['booking_end'] = f'{end:%Y-%m-%d %H:%M}'
        elif (
            test_case
            == VenueWorkingTimeBySpaceIdValidatorTestCase.BOOK_WHOLE_DAY
        ):
            start = monday.replace(
                hour=opening_time // 60, minute=opening_time % 60
            )
            end = monday.replace(
                hour=closing_time // 60, minute=closing_time % 60
            )
            fields['booking_start'] = f'{start:%Y-%m-%d %H:%M}'
            fields['booking_end'] = f'{end:%Y-%m-%d %H:%M}'
        elif (
            test_case
            == VenueWorkingTimeBySpaceIdValidatorTestCase.OPEN_TIME_VIOLATED
        ):
            start = monday.replace(hour=opening_time // 60 - 1, minute=0)
            end = monday.replace(hour=closing_time // 60 - 1, minute=0)
            fields['booking_start'] = f'{start:%Y-%m-%d %H:%M}'
            fields['booking_end'] = f'{end:%Y-%m-%d %H:%M}'
        elif (
            test_case
            == VenueWorkingTimeBySpaceIdValidatorTestCase.CLOSING_TIME_VIOLATED
        ):
            start = monday.replace(hour=opening_time // 60 + 1, minute=0)
            end = monday.replace(hour=closing_time // 60 + 1, minute=0)
            fields['booking_start'] = f'{start:%Y-%m-%d %H:%M}'
            fields['booking_end'] = f'{end:%Y-%m-%d %H:%M}'
        elif (
            test_case
            == VenueWorkingTimeBySpaceIdValidatorTestCase.BOTH_BOUNDARIES_VIOLATED
        ):
            start = monday.replace(
                hour=opening_time // 60, minute=opening_time % 60
            )
            start = start - timedelta(minutes=1)
            end = monday.replace(
                hour=closing_time // 60, minute=closing_time % 60
            )
            end = end + timedelta(minutes=1)
            fields['booking_start'] = f'{start:%Y-%m-%d %H:%M}'
            fields['booking_end'] = f'{end:%Y-%m-%d %H:%M}'
        return ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel.model_validate(fields)
        )

    @staticmethod
    async def _setup_business_hours(conn, venue_id):
        # delete all the venue related working time records
        await conn.execute(
            """
            delete from working_time where venue_id = $1;
            """,
            venue_id,
        )

        open_time = 480  # 8-00
        close_time = 1260  # 21-00

        business_hours = await conn.fetchrow(
            """
            insert into working_time(venue_id, week_day, open_time, close_time)
            select  $1, 1, $2, $3
            returning *;
            """,
            venue_id,
            open_time,
            close_time,
        )
        assert business_hours
        opening_time = business_hours['open_time']
        assert opening_time is not None
        closing_time = business_hours['close_time']
        assert closing_time is not None
        return opening_time, closing_time

    @staticmethod
    async def _setup_availability(booking_start, booking_end, space_id, conn):
        space_availability = await conn.fetchrow(
            """
            insert into space_availability(space_id, slot_from, slot_to, is_opened)
            select $1, $2, $3, true
            returning *;
            """,
            space_id,
            booking_start,
            booking_end,
        )
        assert space_availability

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                VenueWorkingTimeBySpaceIdValidatorTestCase.VALID_WORKING_TIME,
                not_raises(Exception),
            ),
            (
                VenueWorkingTimeBySpaceIdValidatorTestCase.BOOK_WHOLE_DAY,
                not_raises(Exception),
            ),
            (
                VenueWorkingTimeBySpaceIdValidatorTestCase.OPEN_TIME_VIOLATED,
                pytest.raises(ConflictStateError),
            ),
            (
                VenueWorkingTimeBySpaceIdValidatorTestCase.CLOSING_TIME_VIOLATED,
                pytest.raises(ConflictStateError),
            ),
            (
                VenueWorkingTimeBySpaceIdValidatorTestCase.BOTH_BOUNDARIES_VIOLATED,
                pytest.raises(ConflictStateError),
            ),
            (
                VenueWorkingTimeBySpaceIdValidatorTestCase.NOT_WORKING_DAY_BUT_HAS_OPENED_SLOT,
                not_raises(Exception),
            ),
        ],
    )
    async def test_valid_venue_working_time_by_space_id(
        self,
        db_protocol_rollback,
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        validator = VenueWorkingTimeBySpaceIdValidator()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        # get venue ID
        venue_id = await conn.fetchval(
            """
            select  v.venue_id
            from    venue v
            join    "space" s on v.venue_id = s.venue_id
            order by random()
            limit   1;
            """
        )
        assert venue_id

        # get space ID
        space_id = await self._get_space_id(conn, venue_id)

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        validator.input(extracted_space_id_protocol)
        assert not validator.is_active()

        opening_time, closing_time = None, None
        if (
            test_case
            != VenueWorkingTimeBySpaceIdValidatorTestCase.NOT_WORKING_DAY_BUT_HAS_OPENED_SLOT
        ):
            # setup venue business hours
            opening_time, closing_time = await self._setup_business_hours(
                conn, venue_id
            )

        extracted_booking_fields_protocol = (
            self._get_valid_booking_fields_protocol(
                test_case, opening_time, closing_time
            )
        )
        validator.input(extracted_booking_fields_protocol)
        assert not validator.is_active()
        booking_start = (
            extracted_booking_fields_protocol.booking_fields.booking_start
        )
        booking_end = (
            extracted_booking_fields_protocol.booking_fields.booking_end
        )

        if (
            test_case
            == VenueWorkingTimeBySpaceIdValidatorTestCase.NOT_WORKING_DAY_BUT_HAS_OPENED_SLOT
        ):
            await self._setup_availability(
                booking_start, booking_end, space_id, conn
            )

        valid_space_availability_protocol = ValidSpaceAvailabilityProtocol(
            is_valid=True
        )
        validator.input(valid_space_availability_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()

            assert isinstance(result, ValidVenueWorkingTimeProtocol)
            assert result.is_valid


class FailedBookBeforeReasons(enum.Enum):
    BOOK_BEFORE_MIN = 0
    BOOK_BEFORE_MAX = 1
    NO_REASON = 2


@pytest.mark.asyncio
class TestValidBookBefore:
    _fields = {
        'space_configuration_id': 1,
        'attendees': 2,
        'booking_start': '',
        'booking_end': '',
    }

    async def _get_booking_fields_protocol(
        self, db_protocol_rollback, failed_reason
    ):
        fields = self._fields.copy()

        conn = db_protocol_rollback.connection
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            where   s.book_before_min_th is not null
            and     s.book_before_max_th is not null
            order by random()
            limit   1
            """
        )
        assert space_id

        if failed_reason == FailedBookBeforeReasons.NO_REASON:
            # set high level book before limits
            await conn.execute(
                """
                update  "space" s
                set     book_before_min_th = 1
                ,       book_before_max_th = 7200
                where   s.space_id = $1;
                """,
                space_id,
            )
            booking_start = datetime.now() + timedelta(hours=10)
        elif failed_reason == FailedBookBeforeReasons.BOOK_BEFORE_MAX:
            # set low level book before max limit
            await conn.execute(
                """
                update  "space" s
                set     book_before_min_th = 1
                ,       book_before_max_th = 1
                where   s.space_id = $1;
                """,
                space_id,
            )
            booking_start = datetime.now() + timedelta(hours=2)
        else:
            # set low level book before min limit
            await conn.execute(
                """
                    update  "space" s
                    set     book_before_min_th = 7200
                    where   s.space_id = $1;
                    """,
                space_id,
            )
            booking_start = datetime.now() + timedelta(hours=2)

        booking_end = booking_start + timedelta(hours=1)
        fields['space_id'] = space_id
        fields['booking_start'] = f'{booking_start:%Y-%m-%d %H:%M}'
        fields['booking_end'] = f'{booking_end:%Y-%m-%d %H:%M}'
        return ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel.model_validate(fields)
        )

    @pytest.mark.parametrize(
        'failed_reason,expected_error',
        [
            # Valid book before rules - validation passed
            (
                FailedBookBeforeReasons.NO_REASON,
                not_raises(ConflictStateError),
            ),
            # `book_before_max` validation fail -- raise ConflictState
            (
                FailedBookBeforeReasons.BOOK_BEFORE_MAX,
                pytest.raises(ConflictStateError),
            ),
            # `book_before_min` validation fail -- raise ConflictState
            (
                FailedBookBeforeReasons.BOOK_BEFORE_MIN,
                pytest.raises(ConflictStateError),
            ),
        ],
    )
    async def test_valid_book_before_rules(
        self, db_protocol_rollback, failed_reason, expected_error
    ):
        validator = BookBeforeValidator()

        extracted_booking_fields_protocol = (
            await self._get_booking_fields_protocol(
                db_protocol_rollback, failed_reason
            )
        )
        validator.input(extracted_booking_fields_protocol)
        assert not validator.is_active()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        space_id = extracted_booking_fields_protocol.booking_fields.space_id
        validator.input(ExtractedSpaceIdProtocol(space_id=space_id))
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, ValidBookBeforeRulesProtocol)
            assert result.is_allowed


class ValidInventoryLimitsTestCase(enum.Enum):
    ALL_LIMITS_ARE_VALID_NO_UNLIMITED_SERVICES = enum.auto()
    ALL_LIMITS_ARE_VALID_HAS_UNLIMITED_SERVICES = enum.auto()
    UNLIMITED_SERVICE_OUT_OF_LIMITS = enum.auto()


@pytest.mark.asyncio
class TestValidInventoryLimits:
    @staticmethod
    def _get_extracted_order_item_fields_protocol(test_case):
        if (
            test_case
            == ValidInventoryLimitsTestCase.ALL_LIMITS_ARE_VALID_NO_UNLIMITED_SERVICES
        ):
            fields = [
                OrderItemInputModel.model_validate(
                    {
                        'reference_id': 1,
                        'order_item_type': OrderItemTypes.SERVICE,
                        'quantity': 1,
                    }
                )
            ]
        elif (
            test_case
            == ValidInventoryLimitsTestCase.ALL_LIMITS_ARE_VALID_HAS_UNLIMITED_SERVICES
        ):
            fields = [
                OrderItemInputModel.model_validate(
                    {
                        'reference_id': 1,
                        'order_item_type': OrderItemTypes.SERVICE,
                        'quantity': 100,
                    }
                ),
                OrderItemInputModel.model_validate(
                    {
                        'reference_id': 2,
                        'order_item_type': OrderItemTypes.SERVICE,
                        'quantity': 1,
                    }
                ),
            ]
        else:
            fields = [
                OrderItemInputModel.model_validate(
                    {
                        'reference_id': 1,
                        'order_item_type': OrderItemTypes.SERVICE,
                        'quantity': 100,
                    }
                ),
                OrderItemInputModel.model_validate(
                    {
                        'reference_id': 2,
                        'order_item_type': OrderItemTypes.SERVICE,
                        'quantity': 2,
                    }
                ),
            ]

        return ExtractedOrderItemFieldsProtocol(order_item_fields=fields)

    @staticmethod
    def _get_space_service_balance_protocol(test_case):
        if (
            test_case
            == ValidInventoryLimitsTestCase.ALL_LIMITS_ARE_VALID_NO_UNLIMITED_SERVICES
        ):
            balance_records = [
                {
                    'venue_service_id': 1,
                    'system_service_id': 1,
                    'max_inventory': 5,
                    'is_inventory_enabled': True,
                    'remaining_inventory': 3,
                },
                {
                    'venue_service_id': 2,
                    'system_service_id': 2,
                    'max_inventory': 7,
                    'is_inventory_enabled': True,
                    'remaining_inventory': 2,
                },
            ]
        elif (
            test_case
            == ValidInventoryLimitsTestCase.ALL_LIMITS_ARE_VALID_HAS_UNLIMITED_SERVICES
        ):
            balance_records = [
                {
                    'venue_service_id': 1,
                    'system_service_id': 1,
                    'max_inventory': 0,
                    'is_inventory_enabled': False,
                    'remaining_inventory': 0,
                },
                {
                    'venue_service_id': 2,
                    'system_service_id': 2,
                    'max_inventory': 7,
                    'is_inventory_enabled': True,
                    'remaining_inventory': 2,
                },
            ]
        else:
            balance_records = [
                SpaceServiceBalanceModel.model_validate(
                    {
                        'venue_service_id': 1,
                        'system_service_id': 1,
                        'max_inventory': 0,
                        'is_inventory_enabled': False,
                        'remaining_inventory': 0,
                    }
                ),
                SpaceServiceBalanceModel.model_validate(
                    {
                        'venue_service_id': 2,
                        'system_service_id': 2,
                        'max_inventory': 7,
                        'is_inventory_enabled': True,
                        'remaining_inventory': 1,
                    }
                ),
            ]

        return SpaceServiceBalanceProtocol(
            space_service_balance_records=balance_records
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                ValidInventoryLimitsTestCase.ALL_LIMITS_ARE_VALID_NO_UNLIMITED_SERVICES,
                not_raises(Exception),
            ),
            (
                ValidInventoryLimitsTestCase.ALL_LIMITS_ARE_VALID_HAS_UNLIMITED_SERVICES,
                not_raises(Exception),
            ),
            (
                ValidInventoryLimitsTestCase.UNLIMITED_SERVICE_OUT_OF_LIMITS,
                pytest.raises(ConflictStateError),
            ),
        ],
    )
    async def test_valid_inventory_limits(self, test_case, expected_error):
        validator = InventoryLimitsValidator()

        extracted_order_item_fields_protocol = (
            self._get_extracted_order_item_fields_protocol(test_case)
        )
        validator.input(extracted_order_item_fields_protocol)
        assert not validator.is_active()

        space_service_balance_protocol = (
            self._get_space_service_balance_protocol(test_case)
        )
        validator.input(space_service_balance_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, ValidInventoryLimitsProtocol)
            assert result.is_valid


@pytest.mark.asyncio
class TestValidSpaceAvailability:
    _fields = {
        'space_id': 1,
        'space_configuration_id': 1,
        'booking_start': f'{BOOKING_START:%Y-%m-%d %H:%M}',
        'booking_end': f'{BOOKING_END:%Y-%m-%d %H:%M}',
        'attendees': 2,
        'offer_validity_time': 30,
    }

    @staticmethod
    async def _get_valid_space_id(conn):
        space_id = await conn.fetchval(
            """
            select   s.space_id
            from     "space"s
            join     booking b using(space_id)
            order by random()
            limit    1;
            """
        )
        assert space_id
        return space_id

    async def _get_valid_booking_fields_protocol(
        self, conn, space_id, test_case
    ):
        # set the slots the space is closed at
        slot_from = (
            datetime.now()
            .replace(hour=10, minute=0, second=0)
            .replace(tzinfo=pytz.UTC)
        )  # 10-00 UTC
        slot_to = slot_from + timedelta(hours=3)  # 13-00 UTC

        closed_time = await conn.fetchrow(
            """
            insert into space_availability(space_id, slot_from, slot_to, is_opened)
            values      ($1, $2 at time zone 'utc', $3 at time zone 'utc', false)
            returning   *;
            """,
            space_id,
            slot_from,
            slot_to,
        )
        assert closed_time
        assert closed_time.get('slot_from') == slot_from
        assert closed_time.get('slot_to') == slot_to

        fields = self._fields.copy()
        fields['space_id'] = space_id

        if test_case == 'valid_booking_slots':
            # set the booking slots after the space unavailability slot
            booking_start = slot_to + timedelta(hours=4)  # 17-00
            fields['booking_start'] = f'{booking_start:%Y-%m-%d %H:%M}'
            booking_end = booking_start + timedelta(hours=1)  # 18-00
            """
            1. Space is closed from 10-00 to 15-00 UTC.
            2. Booking fields input contains strings "... 17:00" and "... 18:00".
            3. Validator will convert 17:00 and 18:00 from the input to the UTC time with
               the app timezone offset.
            4. 17:00 -> 15:00 (offset is 2 hrs for the Europe/Amsterdam timezone).
            5. 18:00 -> 16:00.
            6. Booking slots after transformation are 15:00 - 16:00.
            7. No overlap with the space unavailable slots 10:00 - 15:00
            """
        elif test_case == 'booking_slot_close_to_lower_bound':
            # set the booking slots close to the lower bound of the existing slot
            booking_start = slot_from - timedelta(hours=1)  # 09-00
            fields['booking_start'] = f'{booking_start:%Y-%m-%d %H:%M}'
            booking_end = slot_from  # 10-00
        else:
            # set the booking slots overlapping with the space unavailability slots
            booking_start = slot_to + timedelta(minutes=5)  # 10-05
            fields['booking_start'] = f'{booking_start:%Y-%m-%d %H:%M}'
            booking_end = booking_start + timedelta(hours=2)  # 12-05
            """
            1. Space is closed from 10-00 to 15-00 UTC.
            2. Booking fields input contains strings "... 10:05" and "... 12:05".
            3. Validator will convert 10:05 and 12:05 from the input to the UTC time with
               the app timezone offset.
            4. 10:05 -> 08:05 (offset is 2 hrs for the Europe/Amsterdam timezone).
            5. 12:05 -> 10:05.
            6. Booking slots after transformation are 08:05 - 10:05.
            7. There is an overlap with the space unavailable slots 10:00 - 15:00
            """

        fields['booking_end'] = f'{booking_end:%Y-%m-%d %H:%M}'
        return ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel.model_validate(fields)
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_booking_slots', not_raises(Exception)),
            ('overlapping_booking_slots', pytest.raises(ConflictStateError)),
            ('booking_slot_close_to_lower_bound', not_raises(Exception)),
        ],
    )
    async def test_valid_space_availability(
        self,
        db_protocol_rollback,
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        validator = SpaceAvailabilityValidator()

        space_id = await self._get_valid_space_id(conn)
        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        validator.input(extracted_space_id_protocol)
        assert not validator.is_active()

        booking_fields_protocol = (
            await self._get_valid_booking_fields_protocol(
                conn, space_id, test_case
            )
        )
        validator.input(booking_fields_protocol)
        assert not validator.is_active()

        validator.input(db_protocol_rollback)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, ValidSpaceAvailabilityProtocol)
            assert result.is_valid


class DisputeOpeningDenialReasons(enum.Enum):
    WRONG_STATUS = 0
    EXPIRED_DEADLINE = 1
    NO_REASONS = 2


@pytest.mark.asyncio
class TestAllowedDisputeOpening:
    @staticmethod
    async def _get_booking_id(db_protocol_rollback, test_case_reason):
        conn = db_protocol_rollback.connection
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    "order" o on b.booking_id = o.booking_id
            order by random()
            limit   1;
            """,
        )
        assert booking_id

        if test_case_reason == DisputeOpeningDenialReasons.NO_REASONS:
            await conn.execute(
                """
                with updated_booking as (
                    update  booking b
                    set     booking_status = 'PASSED'::bookingstatuses
                    ,       booking_end = now() - interval '1 day'
                    ,       booking_start = now() - interval '1 day 1 hour'
                    where   b.booking_id = $1
                )
                update  "order" o
                set     ts_order_dispute_dl = now() + interval '1 hour'
                ,       order_status = 'PAID'::orderstatuses
                ,       order_state = 'PAID'::orderstates
                where   o.booking_id = $1;
                """,
                booking_id,
            )

        if test_case_reason == DisputeOpeningDenialReasons.WRONG_STATUS:
            booking_id = await conn.fetchval(
                """
                select  booking_id
                from    booking
                join    "order" using(booking_id)
                where   booking_status != 'PASSED'::bookingstatuses
                order by random()
                limit   1;
                """
            )
            assert booking_id

        if test_case_reason == DisputeOpeningDenialReasons.EXPIRED_DEADLINE:
            await conn.execute(
                """
                with updated_booking as (
                    update  booking b
                    set     booking_status = 'PASSED'::bookingstatuses
                    ,       booking_end = now() - interval '1 day'
                    ,       booking_start = now() - interval '1 day 1 hour'
                    where   b.booking_id = $1
                )
                update  "order" o
                set     ts_order_dispute_dl = now() - interval '1 hour'
                ,       order_status = 'PAID'::orderstatuses
                ,       order_state = 'PAID'::orderstates
                where   o.booking_id = $1;
                """,
                booking_id,
            )
        return booking_id

    @pytest.mark.parametrize(
        'test_case_reason,is_allowed',
        [
            # Booking with any status except `PASSED` - dispute opening is denied
            (DisputeOpeningDenialReasons.WRONG_STATUS, False),
            # Dispute opening deadline is passed - dispute opening is denied
            (DisputeOpeningDenialReasons.EXPIRED_DEADLINE, False),
            # Booking is passed and deadline is valid - dispute opening is allowed
            (DisputeOpeningDenialReasons.NO_REASONS, True),
        ],
    )
    async def test_allowed_dispute_opening(
        self, db_protocol_rollback, test_case_reason, is_allowed
    ):
        validator = AllowedDisputeOpening()

        booking_id = await self._get_booking_id(
            db_protocol_rollback, test_case_reason
        )
        extracted_booking_id_protocol = ExtractedBookingIdProtocol(
            booking_id=booking_id
        )
        validator.input(extracted_booking_id_protocol)
        assert not validator.is_active()

        validator.input(db_protocol_rollback)
        assert validator.is_active()

        result = await validator.output()
        assert isinstance(result, AllowedDisputeOpeningProtocol)
        assert result.is_dispute_allowed == is_allowed
        assert bool(result.denial_reasons) != is_allowed


@pytest.mark.asyncio
class TestCompletedCreatedSpaceBooking:
    @staticmethod
    def _get_created_booking_protocol():
        record = {
            'booking_id': 7,
            'venue_id': None,
            'space_id': 5,
            'week_number': 2,
            'day_number': 14,
            'slot_start': datetime.now(),
            'slot_end': datetime.now(),
            'space_configuration_id': 1,
            'attendees': 5,
            'reservation_time': 30,
            'order_cancellation_time': None,
            'ts_reservation_end': datetime.now(),
            'is_reservation_extended': False,
            'meeting_name': 'Ax1iClzJqDP8Vm',
            'meeting_description': None,
            'booking_status': BookingStatusTypes.PENDING,
            'booking_type': BookingTypes.DIRECT,
            'offer_validity_time': 9,
            'is_afterpay_requested': False,
            'cancellation_reason': None,
            'is_visible': True,
        }
        return BookingProtocol(booking=BookingModel.model_validate(record))

    @staticmethod
    def _get_created_order_protocol():
        record = {
            'order_id': 6,
            'order_status': OrderStatusTypes.PENDING,
            'order_subtotal': 400.0,
            'service_fee': 40.0,
            'vat_total': 50.0,
            'order_total_vat_excl': 450.0,
            'order_total': 500.0,
            'order_state': OrderStateTypes.PAYMENT_PENDING,
            'ts_order_cancellation_dl': datetime.now() + timedelta(days=2),
            'payment_link': 'http://aUVcar.ZZ',
            'order_dispute_th': 24,
        }
        return OrderProtocol(order=OrderModel.model_validate(record))

    @staticmethod
    def _get_created_order_items_protocol():
        record = {
            'order_item_id': 1,
            'order_id': 6,
            'booking_id': 9,
            'reference_id': 1,
            'order_item_type': 'CONFIGURATION',
            'payment_id': '10',
            'replacement_id': None,
            'order_item_price': 10.0,
            'service_fee_rate': 15,
            'service_fee': 1.5,
            'vat_rate': 0,
            'vat': 0.0,
            'discount': 0,
            'order_item_total': 12.0,
            'quantity': 1,
            'order_item_status': 'PENDING',
            'order_item_description': None,
        }
        return OrderItemsProtocol(order_items=[OrderItemModel(**record)])

    @staticmethod
    def _get_created_invoice_protocol():
        record = {
            'invoice_year': 2020,
            'invoice_month': 7,
            'invoice_number': 1,
            'invoice_id': '2020-7/1',
            'invoice_type': InvoiceTypes.INVOICE.value,
            'order_id': 6,
            'ts_created': datetime.now(),
        }
        return InvoiceProtocol(invoice=InvoiceModel(**record))

    @staticmethod
    async def _get_created_booking_account_protocol(conn):
        account = await conn.fetchrow(
            """
            select * from account order by random() limit 1;
            """
        )
        assert account
        return BookingAccountProtocol(
            booker=AccountModel(**account), payer=None
        )

    async def test_completed_created_space_booking(self, db_protocol_rollback):
        conn = db_protocol_rollback.connection

        validator = CompletedCreatedSpaceBooking()

        created_booking_protocol = self._get_created_booking_protocol()
        validator.input(created_booking_protocol)
        assert not validator.is_active()

        created_order_protocol = self._get_created_order_protocol()
        validator.input(created_order_protocol)
        assert not validator.is_active()

        created_order_items_protocol = self._get_created_order_items_protocol()
        validator.input(created_order_items_protocol)
        assert not validator.is_active()

        created_booking_account_protocol = (
            await self._get_created_booking_account_protocol(conn)
        )
        validator.input(created_booking_account_protocol)
        assert not validator.is_active()

        validator.input(
            AnalyticsWebhookProtocol(analytics_data=MOCKED_ZAPIER_RESPONSE)
        )
        assert not validator.is_active()

        created_invoice_protocol = self._get_created_invoice_protocol()
        validator.input(created_invoice_protocol)
        assert validator.is_active()

        result = await validator.output()

        assert isinstance(result, CompletedCreatedSpaceBookingProtocol)
        assert result.booking
        assert result.order
        assert result.order_items


@pytest.mark.asyncio
class TestCompletedCreatedVenueBooking:
    @staticmethod
    def _get_created_booking_protocol():
        record = {
            'booking_id': 7,
            'venue_id': 1,
            'space_id': None,
            'week_number': 2,
            'day_number': 14,
            'slot_start': datetime.now(),
            'slot_end': datetime.now(),
            'space_configuration_id': None,
            'attendees': 5,
            'reservation_time': 30,
            'order_cancellation_time': None,
            'ts_reservation_end': datetime.now(),
            'is_reservation_extended': False,
            'meeting_name': 'Ax1iClzJqDP8Vm',
            'meeting_description': None,
            'booking_status': BookingStatusTypes.PENDING,
            'booking_type': BookingTypes.DIRECT,
            'is_afterpay_requested': False,
            'offer_validity_time': 9,
            'cancellation_reason': None,
            'is_visible': True,
        }
        return BookingProtocol(booking=BookingModel.model_validate(record))

    @staticmethod
    def _get_created_order_protocol():
        record = {
            'order_id': 6,
            'order_status': OrderStatusTypes.PENDING,
            'order_subtotal': 400.0,
            'service_fee': 40.0,
            'vat_total': 50.0,
            'order_total_vat_excl': 450.0,
            'order_total': 500.0,
            'order_state': OrderStateTypes.PAYMENT_PENDING,
            'ts_order_cancellation_dl': datetime.now() + timedelta(days=2),
            'payment_link': 'http://aUVcar.ZZ',
            'order_dispute_th': 24,
        }
        return OrderProtocol(order=OrderModel.model_validate(record))

    @staticmethod
    def _get_created_order_items_protocol():
        record = {
            'order_item_id': 1,
            'order_id': 6,
            'booking_id': 9,
            'reference_id': 1,
            'order_item_type': 'VENUE',
            'payment_id': '10',
            'replacement_id': None,
            'order_item_price': 10.0,
            'service_fee_rate': 15,
            'service_fee': 1.5,
            'vat_rate': 0,
            'vat': 0.0,
            'discount': 0,
            'order_item_total': 12.0,
            'quantity': 1,
            'order_item_status': 'PENDING',
            'order_item_description': None,
        }
        return OrderItemsProtocol(order_items=[OrderItemModel(**record)])

    @staticmethod
    def _get_created_invoice_protocol():
        record = {
            'invoice_year': 2020,
            'invoice_month': 7,
            'invoice_number': 1,
            'invoice_id': '2020-7/1',
            'invoice_type': InvoiceTypes.INVOICE.value,
            'order_id': 6,
            'ts_created': datetime.now(),
        }
        return InvoiceProtocol(invoice=InvoiceModel(**record))

    async def test_completed_created_space_booking(self):
        validator = CompletedCreatedVenueBooking()

        created_booking_protocol = self._get_created_booking_protocol()
        validator.input(created_booking_protocol)
        assert not validator.is_active()

        created_order_protocol = self._get_created_order_protocol()
        validator.input(created_order_protocol)
        assert not validator.is_active()

        created_order_items_protocol = self._get_created_order_items_protocol()
        validator.input(created_order_items_protocol)
        assert not validator.is_active()

        created_invoice_protocol = self._get_created_invoice_protocol()
        validator.input(created_invoice_protocol)
        assert validator.is_active()

        result = await validator.output()

        assert isinstance(result, CompletedCreatedVenueBookingProtocol)
        assert result.booking
        assert result.order
        assert result.order_items


@pytest.mark.asyncio
class TestRefundPreparation:
    @staticmethod
    async def _get_specific_order_protocol(conn, test_case):
        order = await conn.fetchrow(
            """
            select  o.*
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            where   o.order_status = 'PAID'::orderstatuses
            and     b.booking_status = 'PAID'::bookingstatuses
            and     oi.order_item_status = 'PAID'::orderitemstatuses
            limit   1;
            """
        )
        assert order

        if test_case == 'afterpay_booking_refund':
            await conn.execute(
                """
                update  booking b
                set     is_afterpay_requested = true
                where   b.booking_id = $1;
                """,
                order['booking_id'],
            )
            await conn.execute(
                """
                update  "order" o
                set     total_paid = o.service_fee_total
                where   o.order_id = $1;
                """,
                order['order_id'],
            )

        return OrderProtocol(order=OrderModel(**order))

    @staticmethod
    def _get_allowed_refunding_protocol(test_case):
        return AllowedRefundingProtocol(
            is_refunding_allowed=(test_case != 'refund_not_allowed'),
            denial_reasons=[],
        )

    @staticmethod
    async def _get_all_order_items_protocol(conn, order_id):
        order_items = await conn.fetch(
            """
            select  oi.*
            from    order_item oi
            join    "order" o on oi.order_id = o.order_id
            where   o.order_id = $1;
            """,
            order_id,
        )
        return OrderItemsProtocol(
            order_items=[OrderItemModel(**record) for record in order_items]
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'refund_not_allowed',
            'classic_booking_refund',
            'afterpay_booking_refund',
        ],
    )
    async def test_refund_preparation(self, db_protocol_rollback, test_case):
        conn = db_protocol_rollback.connection
        refund_preparation = RefundPreparation()

        refund_preparation.input(
            self._get_allowed_refunding_protocol(test_case)
        )
        assert not refund_preparation.is_active()

        specific_order_protocol = await self._get_specific_order_protocol(
            conn, test_case
        )
        refund_preparation.input(specific_order_protocol)
        assert not refund_preparation.is_active()

        order_items_protocol = await self._get_all_order_items_protocol(
            conn, specific_order_protocol.order.order_id
        )
        refund_preparation.input(order_items_protocol)
        assert refund_preparation.is_active()

        result = await refund_preparation.output()
        assert isinstance(result, RefundPreparationProtocol)

        if result.refund_body is not None:
            assert (
                float(result.refund_body.amount.value)
                == specific_order_protocol.order.total_paid
            )
        assert result.is_refunding_allowed == (
            test_case != 'refund_not_allowed'
        )


@pytest.mark.asyncio
class TestAllowedCancellation:
    @staticmethod
    async def _get_booking_protocol(
        conn, booking_type, booking_status, has_event_started
    ):
        booking = await conn.fetchrow(
            """
            with _selected_random_booking_id as (
                select  b.booking_id
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                join    order_item oi on b.booking_id = oi.booking_id
                join    rel_booking_account rba on b.booking_id = rba.booking_id
                        and rba.relation_type = 'booker'::bookingaccountrelationtypes
                join    organisation org on b.organisation_id = org.organisation_id
                join    venue v on org.organisation_id = v.organisation_id
                join    "space" s on s.venue_id = v.venue_id
                where   b.reservation_time > 0
                order by  random()
                limit 1
            ),
            _updated_booking as (
                update      booking b
                set         booking_type = $1::bookingtypes
                ,           booking_status = $2::bookingstatuses
                ,           booking_start = (
                                case when $3::boolean then now() at time zone 'utc' + interval '2 days'
                                else now() at time zone 'utc' - interval '1 day'
                                end
                            )
                from        _selected_random_booking_id b2
                where       b.booking_id = b2.booking_id
                returning   b.*
            ),
            _updated_order as (
                update  "order" o
                set     order_status = $2::varchar::orderstatuses
                ,       order_state = 'PAYMENT_PENDING'
                from    _selected_random_booking_id b
                where   o.booking_id = b.booking_id
            )
            select  b.*
            from    _updated_booking b;
            """,
            booking_type,
            booking_status,
            has_event_started,
        )
        assert booking
        booking = BookingModel.model_validate(dict(booking))
        assert booking.booking_type == booking_type
        assert booking_status == booking_status
        return BookingProtocol(booking=booking)

    @staticmethod
    async def _get_order_protocol(conn, booking_id):
        order = await conn.fetchrow(
            """
            select  o.*
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            where   b.booking_id = $1;
            """,
            booking_id,
        )
        assert order
        return OrderProtocol(order=OrderModel(**order))

    @staticmethod
    async def _get_account(conn, is_vendor=True):
        if is_vendor:
            account = await conn.fetchrow(
                """
                select      a.*, r.role_type, aor.organisation_id
                from        account a
                join        account_organisation_role aor on a.account_id = aor.account_id
                join        "role" r on aor.role_id = r.role_id
                order by    random()
                limit       1;
                """
            )
        else:
            account = await conn.fetchrow(
                """
                select      a.*, null as role_type, null as organisation_id
                from        account a
                left join   account_organisation_role aor on a.account_id = aor.account_id
                where       aor.account_id is null
                order by    random()
                limit       1;
                """
            )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'is_cancellation_allowed,booking_type,booking_status,has_event_started,is_vendor',
        [
            # PENDING DIRECT -- cancellation is allowed
            (
                True,
                BookingTypes.DIRECT.value,
                BookingStatusTypes.PENDING.value,
                False,
                False,
            ),
            # PAID DIRECT -- cancellation is allowed
            (
                True,
                BookingTypes.DIRECT.value,
                BookingStatusTypes.PAID.value,
                False,
                False,
            ),
            # PENDING REQUEST -- cancellation allowed
            (
                True,
                BookingTypes.REQUEST.value,
                BookingStatusTypes.PENDING.value,
                False,
                False,
            ),
            # any OFFER -- cancellation is not allowed
            (
                False,
                BookingTypes.OFFER.value,
                BookingStatusTypes.PENDING.value,
                False,
                False,
            ),
            # any PASSED -- cancellation is not allowed
            (
                False,
                BookingTypes.DIRECT.value,
                BookingStatusTypes.PASSED.value,
                False,
                False,
            ),
            # booking event has already started -- cancellation is not allowed for the vendor
            (
                False,
                BookingTypes.DIRECT.value,
                BookingStatusTypes.PAID.value,
                True,
                True,
            ),
        ],
    )
    async def test_allowed_cancellation(
        self,
        db_protocol_rollback,  # conftest fixture
        is_cancellation_allowed,
        booking_type,
        booking_status,
        has_event_started,
        is_vendor,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn, is_vendor)

        allowed_cancellation = AllowedCancellation(request=req)

        booking_protocol = await self._get_booking_protocol(
            conn,
            booking_type,
            booking_status,
            has_event_started,
        )
        if has_event_started:
            booking_protocol.booking.slot_start = 100
        allowed_cancellation.input(booking_protocol)
        assert not allowed_cancellation.is_active()

        booking_id = booking_protocol.booking.booking_id

        order_protocol = await self._get_order_protocol(conn, booking_id)
        allowed_cancellation.input(order_protocol)
        assert allowed_cancellation.is_active()

        result = await allowed_cancellation.output()
        assert isinstance(result, AllowedCancellationProtocol)
        assert result.is_cancellation_allowed == is_cancellation_allowed


@pytest.mark.asyncio
class TestAllowedRefunding:
    @staticmethod
    async def _get_account(conn, test_case):
        if test_case in (
            'user_is_team_member_event_started',
            'user_is_team_member_event_not_started',
            'user_is_team_member_booking_is_free',
            'user_is_team_member_cancellation_deadline_passed',
        ):
            account = await conn.fetchrow(
                """
                with selected_account as (
                    select  a.*
                    ,       r.role_type
                    ,       aor.organisation_id
                    from    account a
                    join    account_organisation_role aor on  a.account_id = aor.account_id
                    join    "role" r on  aor.role_id = r.role_id
                    where   r.role_type = 'OWNER'
                    limit   1
                ),
                updated_aor as (
                    update  account_organisation_role aor
                    set     role_id = (select role_id from role where role_type = 'VENUE_MANAGER'::roletype)
                    where   aor.organisation_id = (select organisation_id from selected_account)
                    returning *
                )
                select  a.*
                ,       r.role_type
                ,       aor.organisation_id
                from    account a
                join    updated_aor aor on  a.account_id = aor.account_id
                join    "role" r on  aor.role_id = r.role_id
                where   r.role_type = 'VENUE_MANAGER'::roletype;
                """,
            )
            assert account
            return AccountModel(**account)

        if test_case in (
            'user_is_host_event_not_started',
            'user_is_host_event_not_started_booking_type_invalid',
            'user_is_host_event_started',
            'user_is_host_booking_is_free',
            'user_is_host_cancellation_deadline_passed',
        ):
            account = await conn.fetchrow(
                """
                select  a.*, r.role_type, aor.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    "role" r on aor.role_id = r.role_id
                where   r.role_type = 'OWNER'::roletype
                order by random()
                limit   1;
                """
            )
        else:
            account = await conn.fetchrow(
                """
                select      a.*, null as role_type, null as organisation_id
                from        account a
                left join   account_organisation_role aor on a.account_id = aor.account_id
                where       aor.account_id is null
                order by    random()
                limit       1;
                """
            )

        assert account
        return AccountModel(**account)

    @staticmethod
    async def _get_specific_booking_protocol(conn, test_case):
        booking_type = BookingTypes.DIRECT.value
        booking_status = BookingStatusTypes.PAID.value

        if test_case == 'user_is_booker_cancellation_deadline_not_expired':
            booking_type = BookingTypes.REQUEST.value
        elif (
            test_case
            == 'user_is_booker_cancellation_deadline_not_expired_booking_status_invalid'
        ):
            booking_status = BookingStatusTypes.PENDING.value

        elif (
            test_case == 'user_is_host_event_not_started_booking_type_invalid'
        ):
            booking_type = BookingTypes.OFFER.value

        booking = await conn.fetchrow(
            """
            with _selected_random_booking_id as (
                select  b.booking_id
                from    booking b
                join    "order" o using(booking_id)
                join    order_item oi using(booking_id)
                join    rel_booking_account rba on b.booking_id = rba.booking_id
                        and rba.relation_type = 'booker'::bookingaccountrelationtypes
                join    account booker on rba.account_id = booker.account_id
                join    organisation org on b.organisation_id = org.organisation_id
                join    venue v on org.organisation_id = v.organisation_id
                join    "space" s on v.venue_id = s.venue_id and s.space_id = b.space_id
                join    account_organisation_role aor on org.organisation_id = aor.organisation_id
                join    "role" r on aor.role_id = r.role_id
                join    account vendor on vendor.account_id = aor.account_id
                where   b.booking_type = 'REQUEST'
                and     o.ts_order_cancellation_dl > now()
                order by random()
                limit    1
            ),
            _updated_booking as (
                update      booking b2
                set         booking_type = $1::bookingtypes
                ,           booking_status = $2::bookingstatuses
                ,           booking_start = (
                                case when $3::boolean then now() at time zone 'utc' - interval '1 day'
                                else now() at time zone 'utc' + interval '1 day'
                                end
                            )
                ,           booking_meta = jsonb_build_object(
                                'venue_working_time', '{}'::int[]
                            )
                from        _selected_random_booking_id b
                where       b2.booking_id = b.booking_id
                returning   b2.*
            ),
            _updated_order as (
                update      "order" o
                set         order_status = $2::text::orderstatuses
                from        _updated_booking b
                where       b.booking_id = o.booking_id
            )
            select  b.*
            from    _updated_booking b
            """,
            booking_type,
            booking_status,
            test_case == 'user_is_booker_cancellation_deadline_passed',
        )
        assert booking
        booking = BookingModel(**booking)
        assert booking.booking_type == booking_type
        assert booking_status == booking_status
        return BookingProtocol(booking=booking)

    @pytest.mark.parametrize(
        'test_case',
        [
            'user_is_host_event_not_started',
            'user_is_host_event_not_started_booking_type_invalid',
            'user_is_host_event_started',
            'user_is_host_booking_is_free',
            'user_is_host_cancellation_deadline_passed',
            'user_is_booker_cancellation_deadline_not_expired',
            'user_is_booker_cancellation_deadline_not_expired_booking_status_invalid',
            'user_is_booker_cancellation_deadline_passed',
            'user_is_booker_booking_is_free',
            'user_is_team_member_event_not_started',
            'user_is_team_member_event_started',
            'user_is_team_member_booking_is_free',
            'user_is_team_member_cancellation_deadline_passed',
        ],
    )
    async def test_allowed_refunding(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn, test_case)

        allowed_refunding = AllowedRefunding(request=req)

        specific_booking_protocol = await self._get_specific_booking_protocol(
            conn,
            test_case,
        )
        if test_case in (
            'user_is_host_event_started',
            'user_is_team_member_event_started',
        ):
            # set booking event start unix timestamp to past date
            specific_booking_protocol.booking.slot_start = 100
        elif test_case in (
            'user_is_host_booking_is_free',
            'user_is_booker_booking_is_free',
            'user_is_team_member_booking_is_free',
        ):
            # set booking coupon
            specific_booking_protocol.booking.booking_meta.coupon = (
                CouponModel.model_validate(
                    {
                        'coupon_id': 1,
                        'account_id': 1,
                        'coupon_code': 'code',
                        'starts_from': datetime.now(),
                        'discount_percentage': 100,
                        'usage_limit': 10,
                        'times_applied': 0,
                        'times_used': 0,
                        'is_active': True,
                        'is_multi_use': False,
                        'ts_created': datetime.now(),
                    }
                )
            )
        allowed_refunding.input(specific_booking_protocol)
        assert not allowed_refunding.is_active()

        booking_id = specific_booking_protocol.booking.booking_id
        extracted_booking_id_protocol = ExtractedBookingIdProtocol(
            booking_id=booking_id
        )
        specific_order = SpecificOrderByBookingId()
        specific_order.input(db_protocol_rollback)
        specific_order.input(extracted_booking_id_protocol)
        specific_order_protocol = await specific_order.output()
        if test_case in (
            'user_is_host_booking_is_free',
            'user_is_booker_booking_is_free',
            'user_is_team_member_booking_is_free',
        ):
            specific_order_protocol.order.order_total = 0

        if test_case in (
            'user_is_booker_cancellation_deadline_passed',
            'user_is_host_cancellation_deadline_passed',
            'user_is_team_member_cancellation_deadline_passed',
        ):
            # set order cancellation deadline unix timestamp to past date
            specific_order_protocol.order.ts_order_cancellation_dl = 100
        allowed_refunding.input(specific_order_protocol)
        assert allowed_refunding.is_active()

        result = await allowed_refunding.output()
        assert isinstance(result, AllowedRefundingProtocol)

        if test_case in (
            'user_is_host_event_not_started',
            'user_is_booker_cancellation_deadline_not_expired',
            'user_is_team_member_event_not_started',
            'user_is_host_cancellation_deadline_passed',
            'user_is_team_member_cancellation_deadline_passed',
        ):
            assert result.is_refunding_allowed
            assert not result.denial_reasons
        else:
            assert not result.is_refunding_allowed
            assert result.denial_reasons


@pytest.mark.asyncio
class TestAllowedFreeBooking:
    @staticmethod
    async def _get_extracted_booking_id_protocol(conn, test_case):
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            order by random()
            limit   1;
            """
        )
        assert booking_id

        if test_case in ('space_has_free_coupon', 'coupon_is_not_free'):
            discount = 50 if test_case == 'coupon_is_not_free' else 100

            # add space coupon
            await conn.execute(
                """
                insert into coupon(space_id, coupon_code, starts_from, discount_percentage)
                select  s.space_id
                ,       'code'
                ,       now()
                ,       $2::int
                from    "space" s
                join    booking b on s.space_id = b.space_id
                where   b.booking_id = $1
                limit   1;
                """,
                booking_id,
                discount,
            )
        elif test_case == 'venue_has_free_coupon':
            # add venue coupon
            await conn.execute(
                """
                insert into coupon(venue_id, coupon_code, starts_from, discount_percentage)
                select  v.venue_id
                ,       'code'
                ,       now()
                ,       100
                from    booking b
                join    "space" s on b.space_id = s.space_id
                join    venue v on s.venue_id = v.venue_id
                where   b.booking_id = $1
                limit   1;
                """,
                booking_id,
            )

        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'space_has_free_coupon',
            'venue_has_free_coupon',
            'coupon_is_not_free',
            'no_coupon',
        ],
    )
    async def test_allowed_free_booking(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = AllowedFreeBooking()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_booking_id_protocol = (
            await self._get_extracted_booking_id_protocol(conn, test_case)
        )
        store.input(extracted_booking_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, AllowedFreeBookingProtocol)
        assert bool(result.is_allowed) == (
            test_case
            in (
                'space_has_free_coupon',
                'venue_has_free_coupon',
            )
        )


@pytest.mark.asyncio
class TestChangeRequestRefundPreparation:
    @staticmethod
    async def _get_booking_protocol(conn, test_case):
        if test_case == 'no_booking':
            return BookingProtocol(booking=None)

        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            where   b.booking_status = 'PAID'::bookingstatuses
            and     o.order_total > 0
            and     now() < b.slot_start
            and     now() < o.ts_order_cancellation_dl
            order by random()
            limit   1;
            """
        )
        assert booking

        if test_case in (
            'original_booking_status_is_not_paid',
            'cancellation_deadline_passed',
            'event_started',
            'booking_is_free',
            'new_booking_has_the_same_total',
            'new_booking_has_higher_total',
            'eligible_for_refund',
        ):
            # create a replacement booking
            replacement_booking = await conn.fetchrow(
                """
                with random_booking as (
                    select  b.booking_id
                    from    booking b
                    join    "order" o on b.booking_id = o.booking_id
                    join    order_item oi on b.booking_id = oi.booking_id
                    where   b.booking_status = 'PENDING'::bookingstatuses
                    and     b.booking_type = 'REQUEST'::bookingtypes
                    and     o.order_status = 'PENDING'::orderstatuses
                    and     oi.order_item_status = 'PENDING'::orderitemstatuses
                    and     o.order_state = 'PAYMENT_PENDING'::orderstates
                    order by random()
                    limit   1
                ),
                _updated_booking as (
                    update  booking b
                    set     origin_id = $1
                    where   b.booking_id = (select booking_id from random_booking)
                    returning booking_id
                )
                select  b.*
                ,       o.order_total
                from   _updated_booking b
                join   "order" o on b.booking_id = o.booking_id;
                """,
                booking['booking_id'],
            )
            assert replacement_booking

            if test_case == 'original_booking_status_is_not_paid':
                await conn.execute(
                    """
                    update  booking b
                    set     booking_status = 'PENDING'::bookingstatuses
                    where   b.booking_id = $1;
                    """,
                    booking['booking_id'],
                )
            elif test_case == 'cancellation_deadline_passed':
                await conn.execute(
                    """
                    update  "order" o
                    set     ts_order_cancellation_dl = now() - interval '1 day'
                    where   o.booking_id = $1;
                    """,
                    booking['booking_id'],
                )
            elif test_case == 'event_started':
                await conn.execute(
                    """
                    update  booking b
                    set     slot_start = now() - interval '1 day'
                    where   b.booking_id = $1;
                    """,
                    booking['booking_id'],
                )
            elif test_case == 'booking_is_free':
                await conn.execute(
                    """
                    update  booking b
                    set     booking_meta = jsonb_build_object(
                                'coupon', jsonb_build_object(
                                    'coupon_id', 1,
                                    'account_id', 1,
                                    'coupon_code', 'code',
                                    'starts_from', now(),
                                    'discount_percentage', 100,
                                    'usage_limit', 10,
                                    'times_applied', 0,
                                    'times_used', 0,
                                    'is_active', true,
                                    'ts_created', now()
                                )
                            )
                    where   b.booking_id = $1;
                    """,
                    booking['booking_id'],
                )
                await conn.execute(
                    """
                    update  "order" o
                    set     order_total = 0
                    where   o.booking_id = $1;
                    """,
                    booking['booking_id'],
                )
            elif test_case == 'new_booking_has_the_same_total':
                await conn.execute(
                    """
                    update  "order" o
                    set     order_total = $1
                    where   o.booking_id = $2;
                    """,
                    replacement_booking['order_total'],
                    booking['booking_id'],
                )
            elif test_case == 'new_booking_has_higher_total':
                await conn.execute(
                    """
                    update  "order" o
                    set     order_total = $1
                    where   o.booking_id = $2;
                    """,
                    replacement_booking['order_total'] - 1,
                    booking['booking_id'],
                )
            else:
                await conn.execute(
                    """
                    update  "order" o
                    set     order_total = $1
                    where   o.booking_id = $2;
                    """,
                    replacement_booking['order_total'] + 100,
                    booking['booking_id'],
                )

        return BookingProtocol(booking=BookingModel(**booking))

    @pytest.mark.parametrize(
        'test_case',
        [
            'no_booking',
            'no_refund_details',
            'no_replacement_booking',
            'original_booking_status_is_not_paid',
            'cancellation_deadline_passed',
            'event_started',
            'booking_is_free',
            'new_booking_has_the_same_total',
            'new_booking_has_higher_total',
            'eligible_for_refund',
        ],
    )
    async def test_change_request_refund_preparation(
        self, db_protocol_rollback, test_case  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        validator = ChangeRequestRefundPreparation()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        booking_protocol = await self._get_booking_protocol(conn, test_case)
        validator.input(booking_protocol)
        assert validator.is_active()

        if test_case == 'no_refund_details':
            await conn.execute(
                """
                delete from booking where booking_id = $1;
                """,
                booking_protocol.booking.booking_id,
            )

        result = await validator.output()
        assert isinstance(result, RefundPreparationProtocol)

        if test_case in (
            'no_booking',
            'no_refund_details',
            'no_replacement_booking',
            'original_booking_status_is_not_paid',
            'cancellation_deadline_passed',
            'event_started',
            'booking_is_free',
            'new_booking_has_the_same_total',
            'new_booking_has_higher_total',
        ):
            assert not result.is_refunding_allowed
            assert not result.refund_body
            assert not result.payment_id
        else:
            assert result.is_refunding_allowed
            assert result.refund_body
            assert result.payment_id


@pytest.mark.asyncio
class TestAllowedBookingRequestDeclining:
    @staticmethod
    async def _get_specific_booking_protocol(
        db_protocol_rollback, booking_type, booking_status, order_state
    ):
        conn = db_protocol_rollback.connection
        booking = await conn.fetchrow(
            """
            with _selected_random_booking_id as (
                select  b.booking_id
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                join    order_item oi on b.booking_id = oi.booking_id
                join    rel_booking_account rba on b.booking_id = rba.booking_id
                        and rba.relation_type = 'booker'::bookingaccountrelationtypes
                join    account as booker on booker.account_id = rba.account_id
                join    organisation org on org.organisation_id = b.organisation_id
                join    venue v on org.organisation_id = v.organisation_id
                join    "space" s on v.venue_id = s.venue_id
                join    account_organisation_role aor on org.organisation_id = aor.organisation_id
                join    "role" r on aor.role_id = r.role_id
                join    geo g on org.coc_geo_id = g.geo_id
                join    account as vendor on vendor.account_id = aor.account_id and r.role_type = 'OWNER'::roletype
                order by  random()
                limit 1
            ),
            _updated_booking as (
                update      booking b
                set         booking_type = $1::bookingtypes
                ,           booking_status = $2::bookingstatuses
                from        _selected_random_booking_id b2
                where       b.booking_id = b2.booking_id
                returning   b.*
            ),
            _updated_order as (
                update  "order" o
                set     order_status = $2::varchar::orderstatuses
                ,       order_state = $3::orderstates
                from    _updated_booking b
                where   o.booking_id = b.booking_id
            )
            select  b.*
            from    _updated_booking b;
            """,
            booking_type,
            booking_status,
            order_state,
        )
        assert booking
        booking = BookingModel(**booking)
        assert booking.booking_type == booking_type
        assert booking_status == booking_status
        return BookingProtocol(booking=booking)

    @pytest.mark.parametrize(
        'is_declining_allowed,booking_type,booking_status,order_state',
        [
            # Valid statuses and states -- declining is allowed
            (
                True,
                BookingTypes.REQUEST.value,
                BookingStatusTypes.PENDING.value,
                OrderStateTypes.HOST_APPROVAL.value,
            ),
            # Booking type is not REQUEST -- declining is not allowed
            (
                False,
                BookingTypes.DIRECT.value,
                BookingStatusTypes.PENDING.value,
                OrderStateTypes.HOST_APPROVAL.value,
            ),
            # Booking status is not PENDING -- declining is not allowed
            (
                False,
                BookingTypes.REQUEST.value,
                BookingStatusTypes.PAID.value,
                OrderStateTypes.HOST_APPROVAL.value,
            ),
            # Order state is not HOST_APPROVAL -- declining is not allowed
            (
                False,
                BookingTypes.REQUEST.value,
                BookingStatusTypes.PENDING.value,
                OrderStateTypes.CUSTOMER_APPROVAL.value,
            ),
        ],
    )
    async def test_allowed_booking_request_declining(
        self,
        db_protocol_rollback,  # conftest fixture
        is_declining_allowed,
        booking_type,
        booking_status,
        order_state,
    ):
        validator = AllowedBookingRequestDeclining()

        specific_booking_protocol = await self._get_specific_booking_protocol(
            db_protocol_rollback, booking_type, booking_status, order_state
        )
        validator.input(specific_booking_protocol)
        assert not validator.is_active()

        booking_id = specific_booking_protocol.booking.booking_id
        extracted_booking_id_protocol = ExtractedBookingIdProtocol(
            booking_id=booking_id
        )
        specific_order = SpecificOrderByBookingId()
        specific_order.input(db_protocol_rollback)
        specific_order.input(extracted_booking_id_protocol)
        specific_order_protocol = await specific_order.output()

        validator.input(specific_order_protocol)
        assert validator.is_active()

        result = await validator.output()
        assert isinstance(result, AllowedBookingDecliningProtocol)
        assert result.is_declining_allowed == is_declining_allowed
