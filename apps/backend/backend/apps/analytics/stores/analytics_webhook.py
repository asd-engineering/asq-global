"""
backend.apps.analytics.stores.analytics_webhook
"""

from _socket import AF_INET
from datetime import datetime
from typing import Any, Dict

from aiohttp import ClientSession, TCPConnector

from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.analytics.types import AnalyticsEventType
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.calendar.stores.protocols import CalendarProtocol
from backend.apps.chat.extractors.protocols import (
    ExtractedChatEventNameProtocol,
)
from backend.apps.chat.stores.protocols import ChatProtocol
from backend.apps.chat.types import ChatMessageType, ChatType
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.apps.venue.stores.protocols import VenueProtocol
from backend.main import logger
from backend.main.settings import settings
from backend.reflow import Flowable
from backend.utils import exceptions
from backend.utils.requests_mocks import MOCKED_ZAPIER_RESPONSE


class AnalyticsWebhook(Flowable):
    """
    CalendarProtocol |
    ChatProtocol |
    ExtractedChatEventNameProtocol |
    SpaceProtocol |
    AccountProtocol |
    OrganisationProtocol |
    VenueProtocol |
    BookingProtocol |
    OrderProtocol |
    OrderItemsProtocol -> ( AnalyticsWebhook ) -> AnalyticsWebhookProtocol
    """

    # Inputs
    _account: AccountProtocol
    _booking: BookingProtocol
    _calendar: CalendarProtocol
    _chat: ChatProtocol
    _extracted_chat_event_name: ExtractedChatEventNameProtocol
    _order: OrderProtocol
    _order_items: OrderItemsProtocol
    _organisation: OrganisationProtocol
    _space: SpaceProtocol
    _venue: VenueProtocol

    def is_active(self):
        """
        Check readiness of the inputs
        """

        return (
            # space visit request flow
            (
                hasattr(self, '_chat')
                and hasattr(self, '_extracted_chat_event_name')
                and hasattr(self, '_space')
            )
            # booking creation flow
            or (
                hasattr(self, '_booking')
                and hasattr(self, '_order')
                and hasattr(self, '_order_items')
            )
            # space creation/deletion flow
            or hasattr(self, '_space')
            # account creation flow
            or hasattr(self, '_account')
            # organisation creation flow
            or hasattr(self, '_organisation')
            # venue creation flow
            or hasattr(self, '_venue')
            # space calendar synchronization flow
            or hasattr(self, '_calendar')
        )

    async def output(self) -> AnalyticsWebhookProtocol:
        """
        Producing strongly typed output for other step-components
        """

        analytics_data = self._prepare_analytics_data()

        if settings.MOCK_ZAPIER_RESPONSE:
            # Analytics webhook is mocked for testing to avoid external calls during the session
            analytics_data.update(MOCKED_ZAPIER_RESPONSE)
            return AnalyticsWebhookProtocol(analytics_data=analytics_data)

        if not analytics_data.get('event_type'):
            logger.warning(
                'No Zapier analytics webhook URL found, event skipped.'
            )
            return AnalyticsWebhookProtocol(analytics_data=analytics_data)

        analytics_webhook_url = settings.ZAPIER_EVENT_WEBHOOKS.get(
            analytics_data['event_type']
        )

        if not analytics_webhook_url:
            return AnalyticsWebhookProtocol(analytics_data=analytics_data)

        try:
            async with ClientSession(
                connector=TCPConnector(
                    use_dns_cache=True, family=AF_INET, verify_ssl=False
                ),
            ) as session:
                async with session.post(
                    url=analytics_webhook_url,
                    json=analytics_data,
                ) as response:
                    """
                    Zapier response example:
                    {
                        "id": "ec22d92d-ab33-4a5c-9ca3-7fef29b93cb9",
                        "request_id": "6274f9b9-b1bf-4c67-86f1-755b3631e670",
                        "attempt": "6274f9b9-b1bf-4c67-86f1-755b3631e670",
                        "status": "success"
                    }
                    """

                    response_json = await response.json()
                    logger.info(
                        'Analytics data has been successfully pushed to Zapier'
                    )
                    logger.info(response_json)
        except Exception as exc:
            logger.error(str(exc))
            raise exceptions.FailedServiceCallError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            analytics_data.update(response_json)
            return AnalyticsWebhookProtocol(analytics_data=analytics_data)

    def _prepare_analytics_data(self) -> Dict[str, Any]:
        """
        Build data for analytics webhook based on the inputs of the component
        """

        user: AccountModel = self._request.get('account')

        analytics_data = {
            'env': 'PRODUCTION'
            if settings.ENVIRONMENT == 'verhuur'
            else 'DEVELOP',
            'event_type': None,
            'request': {
                'remote': self._request.remote,
                'url': self._request.url.human_repr(),
                'user_agent': self._request.headers.get('User-Agent', ''),
            },
            'ts': f'{datetime.now():%Y-%m-%d %H:%M:%S}',
            'user': user.dict(
                include={
                    'account_id',
                    'email',
                    'first_name',
                    'last_name',
                    'phone',
                    'is_subscribed',
                }
            )
            if user
            else None,
        }

        if (
            hasattr(self, '_chat')
            and hasattr(self, '_extracted_chat_event_name')
            and hasattr(self, '_space')
        ):
            chat_event = (
                self._extracted_chat_event_name.event_name
                if self._extracted_chat_event_name
                else None
            )
            chat = self._chat.chat_record
            chat_type = chat.chat_type if chat else None
            space = self._space.space

            if not all(
                [
                    chat_event == ChatMessageType.SPACE_VISIT_REQUESTED,
                    chat_type == ChatType.SPACE.value,
                    user,
                    space,
                ]
            ):
                return analytics_data

            analytics_data[
                'event_type'
            ] = AnalyticsEventType.SPACE_VISIT_REQUESTED.value
            analytics_data['space'] = {
                'space_address': space.address,
                'space_booking_type': space.space_booking_type,
                'space_id': space.space_id,
                'space_name': space.internal_name,
                'space_url': f'{settings.SITE_URL}/customer/space{space.space_url}',
                'venue_name': space.venue_name,
                'organisation_name': space.organisation_name,
            }

        if (
            hasattr(self, '_account')
            and self._account.account
            and self._account.account.is_created
        ):
            registered_user_account = self._account.account

            if not registered_user_account:
                return analytics_data

            analytics_data[
                'event_type'
            ] = AnalyticsEventType.USER_CREATED.value
            analytics_data['user'] = registered_user_account.dict(
                include={
                    'account_id',
                    'email',
                    'first_name',
                    'last_name',
                    'phone',
                    'account_state',
                    'organisation_name',
                    'role_type',
                    'social_networks',
                    'is_subscribed',
                }
            )

        if hasattr(self, '_organisation') and self._organisation.organisation:
            organisation = self._organisation.organisation

            analytics_data[
                'event_type'
            ] = AnalyticsEventType.ORGANISATION_CREATED.value
            analytics_data['organisation'] = organisation.dict(
                include={
                    'address',
                    'coc',
                    'organisation_id',
                    'organisation_name',
                    'vat_number',
                    'vat_rate',
                }
            )

        if hasattr(self, '_venue') and self._venue.venue:
            venue = self._venue.venue
            is_venue_deleted = self._venue.venue.is_deleted
            event_type = (
                AnalyticsEventType.VENUE_DELETED.value
                if is_venue_deleted
                else AnalyticsEventType.VENUE_CREATED.value
            )

            analytics_data['event_type'] = event_type
            analytics_data['venue'] = venue.dict(
                include={
                    'address',
                    'is_active',
                    'organisation_name',
                    'venue_id',
                    'venue_name',
                    'status',
                }
            )
            analytics_data['venue'][
                'venue_url'
            ] = f'{settings.SITE_URL}/customer/venue{venue.venue_url}'

        if (
            hasattr(self, '_booking')
            and self._booking.booking
            and hasattr(self, '_order')
            and self._order.order
            and hasattr(self, '_order_items')
            and self._order_items
        ):
            booking = self._booking.booking
            order = self._order.order
            order_items = self._order_items.order_items

            analytics_data[
                'event_type'
            ] = AnalyticsEventType.DRAFT_BOOKING_CREATED.value
            analytics_data['booking'] = {
                'booking_id': booking.booking_id,
                'booking_status': booking.booking_status,
                'booking_type': booking.booking_type,
                'booking_date': booking.booking_date_as_string,
                'booking_start': booking.booking_start_as_string,
                'booking_end': booking.booking_end_as_string,
                'discount_total': order.discount_total,
                'is_discount_applied': booking.is_discount_applied,
                'order_items': [
                    {
                        'configuration_name': item.configuration_name,
                        'discount': item.discount,
                        'max_guests': item.max_guests,
                        'order_item_name': item.order_item_name,
                        'order_item_price': item.order_item_price,
                        'order_item_total': item.order_item_total,
                        'order_item_type': item.order_item_type,
                        'service_fee': item.service_fee,
                        'service_fee_rate': item.service_fee_rate,
                        'service_name': item.service_name,
                        'service_type': item.service_type,
                        'space_name': item.space_name,
                        'vat': item.vat,
                        'vat_rate': item.vat_rate,
                        'quantity': item.quantity,
                    }
                    for item in order_items
                ],
                'order_state': order.order_state,
                'order_subtotal': order.order_subtotal,
                'order_total': order.order_total,
                'order_total_vat_excl': order.order_total_vat_excl,
                'reservation_time': booking.reservation_time,
                'service_fee': order.service_fee,
                'space_name': booking.space_name,
                'venue_name': booking.venue_name,
                'ts_host_approval_dl': order.ts_host_approval_dl,
                'ts_order_cancellation_dl': order.ts_order_cancellation_dl,
                'ts_reservation_end': booking.ts_reservation_end,
                'vat_total': order.vat_total,
                'coupon_code': booking.booking_meta.coupon.coupon_code
                if booking.booking_meta and booking.booking_meta.coupon
                else None,
            }

        if (
            hasattr(self, '_space')
            and self._space.space
            and not hasattr(self, '_chat')
        ):
            space = self._space.space
            is_space_deleted = self._space.space.is_deleted
            event_type = (
                AnalyticsEventType.SPACE_DELETED.value
                if is_space_deleted
                else AnalyticsEventType.SPACE_CREATED.value
            )

            analytics_data['event_type'] = event_type
            analytics_data['space'] = {
                'space_address': space.address,
                'space_booking_type': space.space_booking_type,
                'space_id': space.space_id,
                'space_name': space.internal_name,
                'space_url': f'{settings.SITE_URL}/customer/space{space.space_url}',
                'venue_name': space.venue_name,
                'organisation_name': space.organisation_name,
            }

        if hasattr(self, '_calendar') and self._calendar.calendar:
            calendar = self._calendar.calendar

            analytics_data[
                'event_type'
            ] = AnalyticsEventType.SPACE_CALENDAR_SYNCHRONIZED.value
            analytics_data['calendar'] = {
                'calendar_name': calendar.calendar_name,
                'profile_name': calendar.profile_name,
                'space_name': calendar.space_name,
            }

        return analytics_data
