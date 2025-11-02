"""
backend.apps.invoice.stores.sent_document
"""


import contextlib
from datetime import datetime
from typing import Any, Dict, List

from buildpg import funcs

from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.types import BookingStatusTypes
from backend.apps.booking_account.types import BookingAccountRelationTypes
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.event.types import EventNames
from backend.apps.invoice.stores.protocols import (
    InvoiceProtocol,
    DocumentSendingProtocol,
)
from backend.apps.invoice.types import InvoiceTypes
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order.types import OrderStateTypes
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.apps.order_item.types import OrderItemTypes
from backend.reflow import Flowable
from backend.utils import exceptions


class SentDocument(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    BookingProtocol |
    OrderProtocol |
    InvoiceProtocol |
    OrderItemsProtocol -> ( SentDocument ) -> DocumentSendingProtocol
    """

    SQL_FILE_PATH: str = 'apps/invoice/queries/invoice_recipients.sql'

    # Inputs
    _booking: BookingProtocol
    _db_connected: DBConnectedProtocol
    _invoice: InvoiceProtocol
    _order: OrderProtocol
    _order_items: OrderItemsProtocol

    async def output(self) -> DocumentSendingProtocol:  # noqa: C901
        """
        Producing strongly typed output for other step-components
        """

        if not self._invoice.invoice:
            return DocumentSendingProtocol(
                is_invoice_sent=False, recipients=[], payload={}
            )

        # send the proof of payment only when the order is `PAID` (for payments)
        # or `REFUNDED` (for refunds)
        if (
            (
                self._order.order.order_state
                not in (
                    OrderStateTypes.PAID,
                    OrderStateTypes.CLOSED_BY_HOST,
                    OrderStateTypes.CLOSED_BY_CUSTOMER,
                )
                and not self._booking.booking.origin_id
            )
            or (
                self._booking.booking.origin_id
                and self._booking.booking.booking_status
                != BookingStatusTypes.PAID.value
            )
            or (
                self._booking.booking.is_afterpay_requested
                and self._order.order.total_paid > 0
            )
        ):
            # do not send financial messages if the order is not paid or refunded
            # or the booking is post-payment
            return DocumentSendingProtocol(
                is_invoice_sent=False, recipients=[], payload={}
            )

        sql_values = self._prepare_sql_values()
        event_name = sql_values.pop('event_name_rare')

        try:
            details = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'order_id': self._order.order.order_id},
            ) from exc

        recipients = details.get('recipients') or {}

        if not details or not recipients:
            return DocumentSendingProtocol(
                is_invoice_sent=False, recipients=[], payload={}
            )

        guest_recipients = recipients.get('guest_recipients', {})
        vendors = recipients.get('vendors', {})
        email_recipients = (
            [user['email'] for user in guest_recipients]
            if guest_recipients
            else []
        )

        if not email_recipients:
            return DocumentSendingProtocol(
                is_invoice_sent=False, recipients=email_recipients, payload={}
            )

        # prepare the proof of payment date representation
        invoice_creation_date = self._invoice.invoice.ts_created
        invoice_as_dict = self._invoice.invoice.model_dump()
        invoice_as_dict['ts_created'] = self._prepare_invoice_date(
            invoice_creation_date
        )

        order_items = self._order_items.order_items

        # sort list items by 1.space/venue, 2.configuration then all the services
        # for better template table ordering
        entity_item_index = [
            order_items.index(order_item)
            for order_item in order_items
            if order_item.order_item_type
            in (OrderItemTypes.SPACE, OrderItemTypes.VENUE)
        ][0]
        # move space or venue item to the top
        order_items.insert(0, order_items.pop(entity_item_index))

        # the configuration item is next
        with contextlib.suppress(IndexError):
            configuration_item_index = [
                order_items.index(order_item)
                for order_item in order_items
                if order_item.order_item_type == OrderItemTypes.CONFIGURATION
            ][0]
            order_items.insert(1, order_items.pop(configuration_item_index))

        # prepare the order object for the template
        order_as_dict = self._order.order.model_dump()
        prepared_order = self._prepare_order(order_as_dict)
        prepared_order[
            'is_afterpay_requested'
        ] = self._booking.booking.is_afterpay_requested

        # prepare the order items object for the template
        order_items_as_dict = [
            order_item.model_dump() for order_item in order_items
        ]
        prepared_order_items = self._prepare_order_items(order_items_as_dict)
        # prepare the VAT calculations
        prepared_vat_breakdown = self._prepare_vat_breakdown(
            order_as_dict, prepared_order_items
        )
        recipient = None
        for user in guest_recipients:
            if user['role'] == BookingAccountRelationTypes.BOOKER.value:
                recipient = user
        prepared_order['recipient'] = recipient
        prepared_order['vendor'] = vendors[0]

        payload = {
            'invoice': invoice_as_dict,
            'order': prepared_order,
            'order_items': prepared_order_items,
            'vat_breakdown': prepared_vat_breakdown,
            'name': recipient['full_name'],
            'locale': recipient['locale'],
            'emails': email_recipients,
            'coupon': {
                'coupon_id': self._booking.booking.booking_meta.coupon.coupon_id
                if self._booking.booking.booking_meta
                and self._booking.booking.booking_meta.coupon
                else None,
                'coupon_code': self._booking.booking.booking_meta.coupon.coupon_code
                if self._booking.booking.booking_meta
                and self._booking.booking.booking_meta.coupon
                else None,
            },
        }

        # insert `task_queue` record
        self.SQL_FILE_PATH = 'apps/base/queries/insert_task_queue.sql'
        sql_values = {
            'event_name': funcs.cast(event_name, 'eventnames'),
            'payload': funcs.cast(payload, 'jsonb'),
        }

        try:
            message_task = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'order_id': self._order.order.order_id,
                    'invoice_id': self._invoice.invoice.invoice_id,
                },
            ) from exc
        else:
            return DocumentSendingProtocol(
                is_invoice_sent=bool(message_task),
                recipients=email_recipients,
                payload=payload,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        event_name = (
            EventNames.INVOICE_ON_REFUND.value
            if self._invoice.invoice.invoice_type == InvoiceTypes.REFUND
            else EventNames.PROOF_OF_PAYMENT.value
        )
        event_name_casted = funcs.cast(event_name, 'varchar')
        order_id = funcs.cast(self._order.order.order_id, 'int')

        return {
            'event_name': event_name_casted,
            'event_name_rare': event_name,
            'order_id': order_id,
        }

    @staticmethod
    def _prepare_invoice_date(date_as_string: str) -> str:
        """
        Create correct invoice creation date representation.
        `04 Aug 2020, 10:16` --> `04/08/2020`.
        """

        date_time_obj = datetime.strptime(date_as_string, '%d %b %Y, %H:%M')
        return f'{date_time_obj:%d/%m/%Y}'

    @staticmethod
    def _prepare_order(order: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format the order keys and values to be compatible with the Jinja template.
        """

        # format the booking slots
        booking_start = datetime.strptime(
            order['booking']['booking_start'], '%d %b %Y, %H:%M'
        )
        booking_end = datetime.strptime(
            order['booking']['booking_end'], '%d %b %Y, %H:%M'
        )
        order['booking']['booking_start'] = f'{booking_start:%H:%M}'
        order['booking']['booking_end'] = f'{booking_end:%H:%M}'
        order['booking']['booking_date'] = f'{booking_start:%d-%m-%Y}'

        return order

    @staticmethod
    def _prepare_order_items(
        order_items: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Format the order items keys and values to be compatible with the Jinja template.
        """

        # add the `order_item_total_vat_excl` key for the email template
        for order_item in order_items:
            order_item['order_item_total_vat_excl'] = round(
                order_item.get('order_item_total', 0.0)
                - order_item.get('vat', 0)
                - order_item.get('service_fee', 0),
                2,
            )

        return order_items

    @staticmethod
    def _prepare_vat_breakdown(
        _: Any, order_items: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Create a VAT breakdown object compatible with the Jinja template.
        """

        vat_breakdown: Dict[str, Any] = {
            'vat_9': {'vat_rate': 9},
            'vat_21': {'vat_rate': 21},
        }
        vat_breakdown['vat_9']['items_total'] = 0.0
        vat_breakdown['vat_9']['vat_total'] = 0.0
        vat_breakdown['vat_21']['items_total'] = 0.0
        vat_breakdown['vat_21']['vat_total'] = 0.0

        for order_item in order_items:
            # service fee is always in 21% VAT
            item_service_fee = float(order_item.get('service_fee', 0.0))
            vat_breakdown['vat_21']['items_total'] += item_service_fee
            vat_breakdown['vat_21']['vat_total'] += float(
                item_service_fee * 0.21
            )

            item_vat_and_fee_excl = float(
                order_item.get('order_item_total_vat_excl', 0.0)
            )

            # get the VAT 9% summary
            if order_item.get('vat_rate') == 9:
                vat_breakdown['vat_9']['items_total'] += item_vat_and_fee_excl
                vat_breakdown['vat_9']['vat_total'] += float(
                    item_vat_and_fee_excl * 0.09
                )

            # get the VAT 21% summary
            elif order_item.get('vat_rate') == 21:
                vat_breakdown['vat_21']['items_total'] += item_vat_and_fee_excl
                vat_breakdown['vat_21']['vat_total'] += float(
                    item_vat_and_fee_excl * 0.21
                )

        vat_breakdown['vat_9']['items_total'] = round(
            vat_breakdown['vat_9']['items_total'], 2
        )
        vat_breakdown['vat_9']['vat_total'] = round(
            vat_breakdown['vat_9']['vat_total'], 2
        )
        vat_breakdown['vat_21']['items_total'] = round(
            vat_breakdown['vat_21']['items_total'], 2
        )
        vat_breakdown['vat_21']['vat_total'] = round(
            vat_breakdown['vat_21']['vat_total'], 2
        )

        return vat_breakdown
