"""
nats_node.transports
"""

import sys
from collections import defaultdict
from typing import Any, Dict, IO, Optional

import pdfkit
from base import settings
from base.logging import logger
from base.settings import WorkEnv
from nats_node.mixins import HelperMixin
from nats_node.services.email_client import POSTMARK_CLIENT
from nats_node.services.sms_client import SpryngClient
from template_engine.template_engine import TemplateEngine


class EmailSender(HelperMixin):
    """
    Transport for sending emails.
    """

    async def send(  # noqa: C901
        self,
        event_name: str,
        payload: Dict[str, Any],
        task_queue_id: Optional[int] = None,
    ) -> Optional[Dict[str, Any]]:
        # sourcery skip: inline-immediately-returned-variable
        """
        Send email with Postmark email client.
        """

        user_locale = payload.get('locale') or 'nl'  # fallback to default locale

        payload_with_urls = self.set_payload_urls(payload)
        localized_payload = await self.localize_payload(
            locale=user_locale, payload=payload_with_urls
        )
        recipients = self.define_email_recipients(localized_payload)

        try:
            locales_object = await self.get_locales_object(
                locale=user_locale,
                root='email',
                key=event_name,
            )
        except (FileNotFoundError, ValueError) as exc:
            logger.error(exc)
            return None

        # replace placeholders with data
        formatted_locales = {}
        for key, value in locales_object.items():
            if isinstance(value, str):
                formatted_locales[key] = value.format(**localized_payload)
            else:
                formatted_locales[key] = value

        title = formatted_locales.pop('title', '')
        text = formatted_locales.pop('text', '')
        locales_slogan = await self.get_locales_object(
            locale=user_locale, root='email', key='email_slogan'
        )
        slogan = locales_slogan.get('text')
        unsubscribe = await self.get_locales_object(
            locale=user_locale, root='email', key='unsubscribe'
        )

        html = TemplateEngine().get_template(
            event_name,
            email_content=text,
            slogan=slogan,
            user_locale=user_locale,
            office_address=settings.OFFICE_ADDRESS,
            kvk=settings.KVK,
            btw=settings.BTW,
            contact_email=settings.CONTACT_EMAIL,
            unsubscribe=unsubscribe,
            **localized_payload,
            **formatted_locales,  # extra text from locales
        )

        # Only for performance tests (K6) and cypress
        if settings.WORK_ENV == WorkEnv.PERFORMANCE_TESTS:
            try:
                import smtplib

                message_for_tests = f'From:{settings.DEFAULT_FROM_EMAIL}\nTo:{recipients}\nSubject: {title}\n{html}'.encode(
                    'utf-8'
                )

                server = smtplib.SMTP(host=settings.MAILCATCHER_HOST, port=1025)
                server.sendmail(
                    settings.DEFAULT_FROM_EMAIL, recipients, message_for_tests
                )
                server.quit()
            except Exception as exc:
                logger.warning(exc)
            return None

        # check the API status
        is_operational = True

        try:
            services = POSTMARK_CLIENT.status.services
        except Exception as exc:
            logger.warning(f'Current Postmark API status can not be checked. {exc}')
        else:
            for service in services:
                service_name = service.get('name')
                service_status = service.get('status')
                if service_name != 'Web App' and service_status == 'DOWN':
                    is_operational = True  # TODO: replace with `False` when the reserve email client is set up
                    logger.warning(
                        f'Current Postmark API status is {service_status} for service {service_name}'
                    )

        if is_operational:
            sent_from = settings.DEFAULT_FROM_EMAIL
            if event_name == 'prospect_request_created_for_host':
                sent_from = 'help@asq.global'

            try:
                email = POSTMARK_CLIENT.emails.Email(
                    From=sent_from,
                    To=recipients,
                    Subject=title,
                    HtmlBody=html,
                    Metadata={'task_queue_id': task_queue_id},
                    Bcc=(
                        [settings.DEFAULT_ASQ_FINANCE_EMAIL]
                        if settings.WORK_ENV == WorkEnv.PRODUCTION
                        and settings.INCLUDE_BCC == 'True'
                        and event_name
                        in {'payment_invoice', 'payout_credit_note', 'refund_invoice'}
                        else None
                    ),
                )

                if 'pytest' not in sys.modules and event_name in {
                    'payment_invoice',
                    'payout_credit_note',
                    'proof_of_payment',
                    'refund_invoice',
                }:
                    # attach PDF (ignore pytest)
                    pdf_attachment = self._create_pdf(html)
                    invoice_name = payload.get('invoice', {}).get(
                        'invoice_id', 'invoice'
                    )
                    email.attach_binary(pdf_attachment, f'asq-global-{invoice_name}.pdf')

                response: Dict[str, Any] = email.send()
                return response
            except Exception as exc:
                logger.error(f'Email sending error. {exc}')
                return None
        else:
            # TODO: call to reserve email client
            logger.info('Calling reserve email client (not implemented)')

        return None

    @staticmethod
    def _create_pdf(html: str) -> Optional[IO[bytes]]:
        """
        Set up pdfkit for the attachment sending and compose PDF attachment as binary.
        """

        path_to_wkhtmltopdf = '/bin/wkhtmltopdf'  # path in the docker container
        pdf_attachment: Optional[IO[bytes]] = None

        try:
            config = pdfkit.configuration(wkhtmltopdf=path_to_wkhtmltopdf)
        except FileNotFoundError as exc:
            logger.warning('Failed to get the path to wkhtmltopdf')
            logger.warning(str(exc))
        else:
            pdf_attachment = pdfkit.from_string(input=html, configuration=config)

        return pdf_attachment

    async def localize_payload(
        self, locale: str, payload: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Translate database enum values received from the application
        """

        order_items = payload.get('order_items', [])

        # localize order item enum value names
        for order_item in order_items:
            if order_item.get('order_item_type') == 'SERVICE':
                order_item['service_name'] = await self.get_translated_value(
                    locale=locale,
                    translation_key='facility',
                    entity_name=order_item.get('service_name'),
                )
            elif order_item.get('order_item_type') == 'CONFIGURATION':
                order_item['configuration_name'] = await self.get_translated_value(
                    locale=locale,
                    translation_key='configurations',
                    entity_name=order_item.get('configuration_name'),
                )
        payload['order_items'] = order_items
        return payload


class SMSSender(HelperMixin):
    """
    Transport for sending SMS messages.
    """

    async def send(  # noqa: C901
        self,
        event_name: str,
        payload: Dict[str, Any],
        task_queue_id: Optional[int] = None,
    ) -> None:
        """
        Send SMS message to the list of recipients via SpryngClient.
        """

        if isinstance(payload, list):
            # if the payload is list with multiple payload objects

            # Filter the list of dicts by the user locale
            # (identical messages are sent to the users with the same locale)
            locales_dict: Dict[str, Any] = defaultdict(list)
            for obj in payload:
                for k, v in obj.items():
                    # {'nl': [{'locale': 'nl', ...}, {'locale': 'nl', ...}],
                    if k == 'locale':
                        # 'en': [{'locale': 'en', ...}, {'locale': 'en', ...}]}
                        if not v:
                            v = 'en'  # fallback to default locale
                        locales_dict[v].append(obj)
        else:
            # if the payload is string with a single payload object
            locales_dict = {payload.get('locale', 'en'): [payload]}

        # For each locale type send the batch SMS messages
        for locale, payload_ in locales_dict.items():
            # do not send `order_paid` SMS for hosts
            if event_name == 'order_paid' and payload_[0].get('booker') is not None:
                continue

            user_name = payload_[0].get('name', '')
            recipients = {
                recipient.get('phone')
                for recipient in payload_
                if recipient.get('phone')
            }

            if not recipients:
                return

            try:
                locales_object = await self.get_locales_object(
                    locale=locale,
                    root='sms',
                    key=event_name,
                )
            except (FileNotFoundError, ValueError) as exc:
                logger.error(exc)
                return

            text = locales_object.get('text', '')
            formatted_message = text.format(user=user_name, **payload_[0])

            if settings.is_develop_env():
                logger.info(
                    f'Sending SMS for users {recipients} with body: {formatted_message}'
                )
            elif settings.WORK_ENV == WorkEnv.PERFORMANCE_TESTS:
                # Only for performance tests (K6)
                return
            else:
                try:
                    client = SpryngClient()
                    await client.message(
                        recipients=list(recipients), message=formatted_message
                    )
                except Exception as exc:
                    logger.error(f'SMS message sending error. {exc}')
