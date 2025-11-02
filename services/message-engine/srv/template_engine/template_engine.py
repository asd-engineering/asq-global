"""
template_engine.template_engine
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

import dateutil.parser as parser
from jinja2 import Environment, PackageLoader, select_autoescape


class TemplateEngineMeta(type):
    """
    The Singleton metaclass for the TemplateEngine.
    """

    _instances: Dict[TemplateEngineMeta, TemplateEngineMeta] = {}

    def __call__(cls, *args, **kwargs):
        """
        Possible changes to the value of the `__init__` argument do not affect
        the returned instance.
        """

        if cls not in cls._instances:
            instance = super().__call__(*args, **kwargs)
            cls._instances[cls] = instance
        return cls._instances[cls]


class TemplateEngine(metaclass=TemplateEngineMeta):
    """
    Engine for templates building with Jinja2
    """

    env: Optional[Environment] = None

    def configure(self):
        """
        Create the Environment
        """

        self.env = Environment(
            loader=PackageLoader('template_engine', 'templates'),
            autoescape=select_autoescape(['html', 'xml']),
        )

        self._add_custom_filters()

    @staticmethod
    def _make_date_string_readable(date_string: str) -> str:
        """
        Add custom date formatting filter.
        It receives a string in a format like `2021-11-27T12:25:46.372Z`, converts it to a python datetime object
        and then formats to a human-readable date like `2021-11-27 12:25:46`.
        """

        native_date_time: datetime = parser.parse(date_string)
        return native_date_time.strftime('%Y-%m-%d %H:%M:%S')

    def _add_custom_filters(self):
        """
        Add custom filters to the Environment.
        """

        self.env.filters['date_string_readable'] = self._make_date_string_readable

    def get_template(self, event_name: str, **kwargs: Any) -> str:
        """
        Get the template from `templates` folder and fill the template
        placeholders with the values provided in kwargs.

        Base template is `general.html` which is used for the majority of the events.
        """

        template_name = TEMPLATE_EVENT_MAP.get(event_name, 'general.html')
        if not self.env:
            return ''

        template = self.env.get_template(template_name)
        return template.render(**kwargs)


TEMPLATE_EVENT_MAP = {
    'first_organisation_created': 'host_welcome.html',
    'new_message_booking_chat_guest': 'chat/booking_chat_message_guest_alert.html',
    'new_message_booking_chat_host': 'chat/booking_chat_message_host_alert.html',
    'new_message_space_chat_guest': 'chat/space_chat_message_guest_alert.html',
    'new_message_space_chat_host': 'chat/space_chat_message_host_alert.html',
    'new_message_support_chat_admin': 'chat/support_chat_message_admin_alert.html',
    'new_message_support_chat_user': 'chat/support_chat_message_user_alert.html',
    'new_message_venue_chat_guest': 'chat/venue_chat_message_guest_alert.html',
    'new_message_venue_chat_host': 'chat/venue_chat_message_host_alert.html',
    'order_paid': 'booking_confirmation.html',
    'organisation_banned': 'organisation_banned.html',
    'organisation_rating_critical': 'organisation_rating_critical.html',
    'payment_invoice': 'invoice.html',
    'payout_credit_note': 'payout.html',
    'post_payment_confirmation_for_host': 'post_payment_confirmation_for_host.html',
    'proof_of_payment': 'proof_of_payment.html',
    'prospect_request_approved_for_guest': 'prospect_request_approved_for_guest.html',
    'prospect_request_approved_for_host': 'prospect_request_approved_for_host.html',
    'prospect_request_created_for_host': 'prospect_request_created_for_host.html',
    'prospect_request_unsubscribed_for_host': 'prospect_request_unsubscribed_for_host.html',
    'refund_invoice': 'refund.html',
    'welcome_email': 'welcome_email.html',
}
