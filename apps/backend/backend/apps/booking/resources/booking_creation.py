"""
backend.apps.booking.resources.booking_creation
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.extracted_account_id import (
    ExtractedAccountId_,
)
from backend.apps.analytics.stores.analytics_webhook import AnalyticsWebhook
from backend.apps.base.extractors.extracted_pagination import (
    ExtractedPagination_,
)
from backend.apps.base.protocols import IntroProtocol
from backend.apps.booking.extractors.extracted_booking_edit_mode import (
    ExtractedBookingEditMode_,
)
from backend.apps.booking.extractors.extracted_booking_fields import (
    ExtractedBookingFields_,
)
from backend.apps.booking.extractors.extracted_booking_timeslots_ import (
    ExtractedBookingTimeslots_,
)
from backend.apps.booking.signals.space_booking_created import (
    SpaceBookingCreated,
)
from backend.apps.booking.stores.booking_calculation import BookingCalculation
from backend.apps.booking.stores.calculated_booking_type import (
    CalculatedBookingType,
)
from backend.apps.booking.stores.created_space_booking import (
    CreatedSpaceBooking,
)
from backend.apps.booking.stores.force_cancel import ForceCancel
from backend.apps.booking.validators.completed_created_space_booking import (
    CompletedCreatedSpaceBooking,
)
from backend.apps.booking.validators.booking_rules_validation import (
    BookBeforeValidator,
    BookingLimitValidator,
    SpaceBookingSlotsValidator,
    SpaceAvailabilityValidator,
    VenueWorkingTimeBySpaceIdValidator,
    InventoryLimitsValidator,
    SpaceActivityValidator,
    AttendeesValidator,
    MandatoryServicesValidator,
)
from backend.apps.booking_account.stores.created_booking_account import (
    CreatedBookingAccount,
)
from backend.apps.calendar.stores.all_calendars import AllCalendarsByBookingId
from backend.apps.calendar.stores.calendar_client import CalendarClients
from backend.apps.calendar.stores.deleted_calendar_event import (
    DeletedCalendarBookingEvent,
)
from backend.apps.calendar.stores.space_calendar_access import (
    MultipleSpaceCalendarAccess,
)
from backend.apps.coupon.extractors.extracted_coupon_id import (
    ExtractedCouponId_,
)
from backend.apps.coupon.stores.specific_coupon import SpecificCoupon
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.inventory.stores.space_service_balance import (
    SpaceServiceBalance,
)
from backend.apps.invoice.stores.created_invoice import CreatedInvoice
from backend.apps.order.stores.created_space_order import CreatedSpaceOrder
from backend.apps.order_item.extractors.extracted_order_item_fields import (
    ExtractedOrderItemFields,
)
from backend.apps.order_item.stores.bulk_created_space_order_items import (
    BulkCreatedSpaceOrderItems,
)
from backend.apps.space.extractors.extracted_space_id_ import ExtractedSpaceId_
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.views import action


class BookingCreation:
    """
    Mixin which adds an action to create a booking for a space
    """

    @action(r'booking/space', 'POST', permissions=IsAuthenticated)
    async def create_space_booking(self, request: web.Request) -> web.Response:
        """
        Creates a space booking
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._booking_creation_flow(
                connection, request
            ).resolved(intro),
            request.app['pool'],
            global_transaction=True,
        )

        if outro.is_ready and outro.response is not None:
            return outro.response

        # Otherwise
        raise exceptions.ProcessingError(
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity=self.__class__.__name__,
            error_text=f'{self.__class__.__name__} flow is not completed',
        )

    @staticmethod
    def _booking_creation_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'all_calendars_by_booking_id': AllCalendarsByBookingId(),
                    'analytics_webhook': AnalyticsWebhook(request=request),
                    'attendees_validator': AttendeesValidator(),
                    'book_before_validator': BookBeforeValidator(),
                    'booking_calculation': BookingCalculation(request=request),
                    'booking_limit_validator': BookingLimitValidator(),
                    'bulk_created_order_items': BulkCreatedSpaceOrderItems(),
                    'calculated_booking_type': CalculatedBookingType(),
                    'calendar_clients': CalendarClients(),
                    'completed_created_booking': CompletedCreatedSpaceBooking(),
                    'created': SpaceBookingCreated(),
                    'created_booking': CreatedSpaceBooking(),
                    'created_booking_account': CreatedBookingAccount(
                        request=request
                    ),
                    'created_invoice': CreatedInvoice(),
                    'created_order': CreatedSpaceOrder(),
                    'db_connected': DBConnector(connection),
                    'deleted_calendar_event': DeletedCalendarBookingEvent(),
                    'extracted_account_id': ExtractedAccountId_(),
                    'extracted_booking_edit_mode': ExtractedBookingEditMode_(),
                    'extracted_coupon_id': ExtractedCouponId_(),
                    'extracted_booking_fields': ExtractedBookingFields_(),
                    'extracted_booking_timeslots': ExtractedBookingTimeslots_(),
                    'extracted_order_item_fields': ExtractedOrderItemFields(),
                    'extracted_pagination': ExtractedPagination_(
                        is_enabled=False
                    ),
                    'extracted_space_id': ExtractedSpaceId_(),
                    'force_cancel': ForceCancel(),
                    'inventory_limits_validator': InventoryLimitsValidator(),
                    'mandatory_services_validator': MandatoryServicesValidator(),
                    'multiple_space_calendar_access': MultipleSpaceCalendarAccess(),
                    'space_activity_validator': SpaceActivityValidator(),
                    'space_availability_validator': SpaceAvailabilityValidator(),
                    'space_booking_slots_validator': SpaceBookingSlotsValidator(),
                    'space_service_balance': SpaceServiceBalance(),
                    'specific_coupon': SpecificCoupon(),
                    'working_time_validator': VenueWorkingTimeBySpaceIdValidator(),
                }
            )
            .with_relations(
                {
                    'created': {
                        # check the booking, order, order items, invoice and booker relation are created
                        'completed_created_booking': {
                            # create booking
                            'created_booking': [
                                'db_connected',
                                'extracted_booking_fields',
                                'extracted_booking_edit_mode',
                                'extracted_space_id',
                                {
                                    # validate the booking number limit per day
                                    'booking_limit_validator': [
                                        'db_connected',
                                        'extracted_space_id',
                                        'extracted_booking_fields',
                                        'extracted_booking_edit_mode',
                                    ],
                                    # validate the attendees number against the selected space configuration capacity
                                    'attendees_validator': [
                                        'db_connected',
                                        'extracted_space_id',
                                        'extracted_booking_fields',
                                        'extracted_order_item_fields',
                                    ],
                                    # validate the booking is made withing the venue working time
                                    'working_time_validator': [
                                        'db_connected',
                                        'extracted_booking_fields',
                                        'extracted_space_id',
                                        {
                                            # validate the booking doesn't overlap any closet availability slot
                                            'space_availability_validator': [
                                                'db_connected',
                                                'extracted_booking_fields',
                                                'extracted_space_id',
                                            ]
                                        },
                                    ],
                                    # validate the booking doesn't overlap with other bookings
                                    'space_booking_slots_validator': [
                                        'db_connected',
                                        'extracted_booking_fields',
                                        'extracted_space_id',
                                        'extracted_booking_edit_mode',
                                    ],
                                    # validate the booking time doesn't break the `book before` rule
                                    'book_before_validator': [
                                        'db_connected',
                                        'extracted_booking_fields',
                                        'extracted_space_id',
                                    ],
                                    'space_activity_validator': [
                                        'extracted_account_id',
                                        'db_connected',
                                        'extracted_space_id',
                                    ],
                                    # validate the mandatory services are selected
                                    'mandatory_services_validator': [
                                        'db_connected',
                                        'extracted_order_item_fields',
                                        'extracted_space_id',
                                    ],
                                    # validate the selected facilities fit the inventory limits
                                    'inventory_limits_validator': [
                                        'extracted_order_item_fields',
                                        {
                                            'space_service_balance': [
                                                'db_connected',
                                                'extracted_space_id',
                                                'extracted_booking_timeslots',
                                                'extracted_pagination',
                                                'extracted_booking_edit_mode',
                                            ]
                                        },
                                    ],
                                    # cancel unpaid reservation (skipped if the booking is created in edit mode)
                                    'force_cancel': [
                                        'db_connected',
                                        'extracted_booking_fields',
                                        'extracted_booking_edit_mode',
                                    ],
                                    # delete booking event from all related external synchronized space calendars
                                    'deleted_calendar_event': [
                                        'force_cancel',
                                        {
                                            # initialize calendar clients
                                            'calendar_clients': [
                                                'db_connected',
                                                {
                                                    # get all currently synchronized calendars with the booked space
                                                    'all_calendars_by_booking_id': [
                                                        'force_cancel',
                                                        'db_connected',
                                                    ],
                                                    # get access tokens to all related calendars
                                                    'multiple_space_calendar_access': [
                                                        'db_connected',
                                                        'force_cancel',
                                                    ],
                                                },
                                            ],
                                        },
                                        'all_calendars_by_booking_id',
                                    ],
                                    'booking_calculation': [
                                        'db_connected',
                                        'extracted_booking_fields',
                                        'extracted_coupon_id',
                                        'extracted_order_item_fields',
                                        'extracted_booking_edit_mode',
                                    ],
                                    # get active coupon for the given booking (if exists)
                                    'specific_coupon': [
                                        'db_connected',
                                        'extracted_coupon_id',
                                    ],
                                    # define booking type
                                    'calculated_booking_type': [
                                        'db_connected',
                                        'extracted_booking_edit_mode',
                                        'extracted_booking_fields',
                                        'extracted_space_id',
                                        'specific_coupon',
                                    ],
                                },
                            ],
                            # create booking-account relation
                            'created_booking_account': [
                                'db_connected',
                                'created_booking',
                            ],
                            # create an order
                            'created_order': [
                                'db_connected',
                                'extracted_booking_fields',
                                'extracted_booking_edit_mode',
                                'created_booking',
                                'booking_calculation',
                            ],
                            # create an invoice
                            'created_invoice': [
                                'created_order',
                                'db_connected',
                            ],
                            # create order items
                            'bulk_created_order_items': [
                                'db_connected',
                                'extracted_order_item_fields',
                                'booking_calculation',
                                'created_booking',
                                'created_order',
                                'extracted_booking_fields',
                                'extracted_booking_edit_mode',
                            ],
                            # push analytics data
                            'analytics_webhook': [
                                'created_booking',
                                'created_order',
                                'bulk_created_order_items',
                            ],
                        }
                    }
                }
            )
        )
