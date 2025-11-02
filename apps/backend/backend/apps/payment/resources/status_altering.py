"""
backend.apps.payment.resources.status_altering
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.booking.stores.deleted_original_booking import (
    CancelledOriginalBooking,
)
from backend.apps.booking.stores.specific_booking import SpecificBooking
from backend.apps.coupon.stores.used_coupon import UsedCoupon
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.invoice.stores.sent_document import SentDocument
from backend.apps.invoice.stores.specific_invoice import (
    SpecificInvoiceByPaymentInfo,
)
from backend.apps.payment.extractors.extracted_payment_token import (
    ExtractedPaymentToken,
)
from backend.apps.payment.stores.created_payment_link import (
    RecreatedPaymentLink,
)
from backend.apps.payment.stores.payment_service import PaymentService
from backend.apps.payment.stores.payment_info import PaymentInfo
from backend.apps.payment.signals.status_altered import StatusAltered
from backend.apps.payment.mappings.payment_to_order_status import (
    PaymentToOrderStatus,
)
from backend.apps.payment.mappings.payment_to_order_item_status import (
    PaymentToOrderItemStatus,
)
from backend.apps.payment.mappings.payment_to_booking_status import (
    PaymentToBookingStatus,
)
from backend.apps.order.stores.updated_order_status import UpdatedOrderStatus
from backend.apps.order_item.stores.updated_order_item_status import (
    UpdatedOrderItemStatus,
)
from backend.apps.booking.stores.updated_booking_status import (
    UpdatedBookingStatus,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class StatusAltering:
    """
    Mixin which adds an action to react on the status change
    """

    @action('payment/status/alter/', 'POST', permissions=AllowAny)
    async def alter_payment_status(self, request: web.Request) -> web.Response:
        """
        Alters the payment status
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._status_altering_flow(connection).resolved(intro)
            ),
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
    def _status_altering_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'cancelled_original_booking': CancelledOriginalBooking(),
                    'db_connected': DBConnector(connection),
                    'extracted_payment_token': ExtractedPaymentToken(),
                    'payment_info': PaymentInfo(),
                    'payment_service': PaymentService(),
                    'payment_to_booking_status': PaymentToBookingStatus(),
                    'payment_to_order_item_status': PaymentToOrderItemStatus(),
                    'payment_to_order_status': PaymentToOrderStatus(),
                    'recreated_payment_link': RecreatedPaymentLink(),
                    'sent_proof_of_payment': SentDocument(),
                    'specific_booking': SpecificBooking(),
                    'specific_invoice': SpecificInvoiceByPaymentInfo(),
                    'status_altered': StatusAltered(),
                    'updated_booking_status': UpdatedBookingStatus(),
                    'updated_order_items_status': UpdatedOrderItemStatus(),
                    'updated_order_status': UpdatedOrderStatus(),
                    'used_coupon': UsedCoupon(),
                }
            )
            .with_relations(
                {
                    'status_altered': {
                        # update order status
                        'updated_order_status': [
                            'db_connected',
                            {
                                'payment_info': [
                                    'payment_service',
                                    'extracted_payment_token',
                                ],
                                'payment_to_order_status': 'payment_info',
                            },
                        ],
                        # update order items status
                        'updated_order_items_status': [
                            'db_connected',
                            'payment_info',
                            {'payment_to_order_item_status': 'payment_info'},
                        ],
                        # update booking status
                        'updated_booking_status': [
                            'db_connected',
                            'payment_info',
                            {'payment_to_booking_status': 'payment_info'},
                        ],
                        # send proof of payment or refund emails
                        'sent_proof_of_payment': [
                            'db_connected',
                            'updated_order_status',
                            'updated_order_items_status',
                            {
                                # get proof of payment
                                'specific_invoice': [
                                    'db_connected',
                                    'payment_info',
                                ],
                                # get booking
                                'specific_booking': [
                                    'db_connected',
                                    'updated_booking_status',
                                ],
                            },
                        ],
                        # refresh the payment link if needed
                        'recreated_payment_link': [
                            'payment_service',
                            'payment_info',
                            'db_connected',
                        ],
                        # update discount coupon status
                        'used_coupon': [
                            'updated_booking_status',
                            'db_connected',
                        ],
                        # cancel original booking (in case the change request is paid)
                        'cancelled_original_booking': [
                            'db_connected',
                            'payment_info',
                        ],
                    }
                }
            )
        )
