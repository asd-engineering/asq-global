"""
backend.apps.booking.resources.creating_venue_booking
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.booking.extractors.extracted_booking_edit_mode import (
    ExtractedBookingEditMode_,
)
from backend.apps.booking.extractors.extracted_booking_fields import (
    ExtractedBookingFields_,
)
from backend.apps.booking.signals.venue_booking_created import (
    VenueBookingCreated,
)
from backend.apps.booking.stores.created_venue_booking import (
    CreatedVenueBooking,
)
from backend.apps.booking.stores.force_cancel import ForceCancel
from backend.apps.booking.validators.completed_created_venue_booking import (
    CompletedCreatedVenueBooking,
)
from backend.apps.booking.validators.booking_rules_validation import (
    VenueBookingSlotsValidator,
    VenueWorkingTimeByVenueIdValidator,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.invoice.stores.created_invoice import CreatedInvoice
from backend.apps.order.stores.created_venue_order import CreatedVenueOrder
from backend.apps.order_item.extractors.extracted_order_item_fields import (
    ExtractedOrderItemFields,
)
from backend.apps.order_item.stores.bulk_created_venue_order_items import (
    BulkCreatedVenueOrderItems,
)
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.views import action


class CreatingVenueBooking:
    """
    Mixin which adds an action to create a booking for the whole venue
    """

    @action(r'booking/venue', 'POST', permissions=IsAuthenticated)
    async def create_venue_booking(self, request: web.Request) -> web.Response:
        """
        Creates the booking
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._venue_booking_creation_flow(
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
    def _venue_booking_creation_flow(
        connection: PoolConnectionProxy,
        request: web.Request,
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'bulk_created_order_items': BulkCreatedVenueOrderItems(),
                    'completed_created_booking': CompletedCreatedVenueBooking(),
                    'created': VenueBookingCreated(),
                    'created_booking': CreatedVenueBooking(request=request),
                    'created_invoice': CreatedInvoice(),
                    'created_order': CreatedVenueOrder(),
                    'db_connected': DBConnector(connection),
                    'extracted_booking_edit_mode': ExtractedBookingEditMode_(),
                    'extracted_booking_fields': ExtractedBookingFields_(),
                    'extracted_order_item_fields': ExtractedOrderItemFields(),
                    'extracted_venue_id': ExtractedVenueId_(),
                    'force_cancel': ForceCancel(),
                    'venue_booking_slots_validator': VenueBookingSlotsValidator(),
                    'working_time_validator': VenueWorkingTimeByVenueIdValidator(),
                }
            )
            .with_relations(
                {
                    'created': {
                        'completed_created_booking': {
                            'created_booking': [
                                'db_connected',
                                'extracted_booking_fields',
                                'extracted_booking_edit_mode',
                                'extracted_venue_id',
                                {
                                    'working_time_validator': [
                                        'db_connected',
                                        'extracted_booking_fields',
                                        'extracted_venue_id',
                                    ],
                                    'venue_booking_slots_validator': [
                                        'db_connected',
                                        'extracted_booking_fields',
                                        'extracted_venue_id',
                                        'extracted_booking_edit_mode',
                                    ],
                                    'force_cancel': [
                                        'db_connected',
                                        'extracted_booking_fields',
                                        'extracted_booking_edit_mode',
                                    ],
                                },
                            ],
                            'created_order': [
                                'db_connected',
                                'extracted_booking_fields',
                                'created_booking',
                            ],
                            'created_invoice': [
                                'db_connected',
                                'created_order',
                            ],
                            'bulk_created_order_items': [
                                'db_connected',
                                'extracted_order_item_fields',
                                'created_booking',
                                'created_order',
                            ],
                        }
                    }
                }
            )
        )
