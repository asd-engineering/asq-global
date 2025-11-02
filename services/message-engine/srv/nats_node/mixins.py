"""
nats_node.mixins
"""

import json
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiofiles

from base import settings


class HelperMixin:
    async def send(
        self, event_name: str, payload: Dict[str, Any], task_queue_id: Optional[int]
    ) -> Optional[Dict[str, Any]]:
        raise NotImplementedError

    @staticmethod
    def set_payload_urls(payload: Dict[str, Any]) -> Dict[str, Any]:
        # sourcery skip: dict-assign-update-to-union
        """
        Add email auth token to the URLs to allow users be automatically logged in when clicking the links in the email.

        1. Homepage URL -> 'https://asq.global?email_token=a3cfbd7f'
        2. Space page URL ->
            `https://asq.global?email_token=a3cfbd7f&redirect_url=/customer/space/cZ13VqDl/rotterdam-brainpark/102`
        3. Booking URL -> `https://asq.global?email_token=a3cfbd7f&redirect_url=/bookings/1251`
        4. Chat URL -> `https://asq.global?email_token=a3cfbd7f&redirect_url=/chat/0a18b6f8a0e0062d9c82b7e0d45ce879`
        5. UTM tags -> 'https://asq.global?email_token=a3cfbd7f&utm_id=booking_paid&utm_source=email&utm_medium=email'
        """

        additional_query_params = {}
        email_token = payload.get('email_token', '')
        user_locale = payload.get('locale', 'nl').lower()
        space = payload.get('space', {})
        space_url = space.get('space_url')
        booking = payload.get('booking', {})
        booking_id = booking.get('booking_id') or payload.get('booking_id')
        chat_id = payload.get('chat_id')
        main_url = settings.SITE_URL

        # get redirect URL from server or use default, where the user will be redirected after clicking the action
        # button in the email
        redirect_url = payload.get('redirect_url', settings.SITE_URL)

        # add UTm tags to the URL
        utm_tags = payload.get('utm_tags', {})
        additional_query_params.update(utm_tags)

        # add email token to the URL
        if email_token:
            additional_query_params['email_token'] = email_token

        # add URL to the space page
        if space_url:
            space_redirect_url = f'/{f"{user_locale}/" if user_locale != "nl" else ""}customer/space{space_url}'
            additional_query_params['redirect_url'] = space_redirect_url

        # add URL to the booking page
        if booking_id:
            booking_redirect_url = f'/{f"{user_locale}/" if user_locale != "nl" else ""}bookings/{booking_id}'

            additional_query_params['redirect_url'] = booking_redirect_url

        # add URL to the chat page
        if chat_id:
            chat_redirect_url = (
                f'/{f"{user_locale}/" if user_locale != "nl" else ""}chat/{chat_id}'
            )

            additional_query_params['redirect_url'] = chat_redirect_url

        if space_url:
            space_url_for_the_email_button = (
                f'{settings.SITE_URL}?{urllib.parse.urlencode(additional_query_params)}'
            )
            space['space_url'] = space_url_for_the_email_button
            payload['space'] = space
        if booking_id:
            booking_url_for_the_email_button = (
                f'{settings.SITE_URL}?{urllib.parse.urlencode(additional_query_params)}'
            )
            booking['booking_url'] = booking_url_for_the_email_button
            payload['booking'] = booking
        if chat_id:
            chat_url_for_the_email_button = (
                f'{settings.SITE_URL}?{urllib.parse.urlencode(additional_query_params)}'
            )
            payload['chat_link'] = chat_url_for_the_email_button

        # add redirect URL back to the payload
        if additional_query_params:
            payload[
                'site_url'
            ] = f'{redirect_url}?{urllib.parse.urlencode(additional_query_params)}'
        else:
            payload['site_url'] = redirect_url

        payload['main_url'] = main_url

        return payload

    @staticmethod
    async def get_locales_object(locale: str, root: str, key: str) -> Any:
        """
        Get json object from locales submodule using the provided locale name, root folder name and key name.
        Supported event types: 'email', 'sms'.

        Input examples:
        locale: 'en'
        event_type: 'sms'
        event_name: 'order_paid'

        Output example:
        {
            "title": "Message title",
            "text": "Message text"
        }
        """

        if not all([locale, root, key]):
            raise ValueError('`locale`, `root` and `key` are mandatory parameters')

        locale = locale.lower()
        filename = f'{locale}.{root}.json' if root in {'sms', 'email'} else None

        if filename is None:
            raise ValueError(f'Unknown root {root}')

        path = Path(__file__).resolve().parents[1] / 'locales' / locale / filename
        if not path.exists() or not path.is_file():
            raise FileNotFoundError(f'File does not exist: {path}')

        async with aiofiles.open(path) as json_file:
            file_content: Dict[str, Any] = json.loads(await json_file.read())

        high_level_key = 'email_engine' if root == 'email' else 'sms_engine'

        if event_template_content := file_content.get(high_level_key, {}).get(key, {}):
            return event_template_content
        else:
            raise ValueError(
                f'{key} does not exist in the path {path} under the high level key {high_level_key}'
            )

    @staticmethod
    async def get_translated_value(
        locale: str, translation_key: str, entity_name: str
    ) -> Any:
        """
        Get translations for the order items enum values.
        Supported event types: 'facility', 'configurations'

        Input examples:
        locale: 'en'
        translation_key: 'facility'
        entity_name: 'stage_parts'

        Output example: `Stage parts`

        Input examples:
        locale: 'nl'
        translation_key: 'configurations'
        entity_name: 'U_SHAPE'

        Output example: `U-vorm`
        """

        if not all([locale, translation_key, entity_name]):
            raise ValueError(
                '`locale`, `translation_key` and `entity_name` are mandatory parameters'
            )

        locale = locale.lower()
        translations_filename = f'{locale}.filter.json'
        if translations_filename is None:
            raise ValueError(f'Can not find translations file for {translation_key}')

        path = (
            Path(__file__).resolve().parents[1]
            / 'locales'
            / locale
            / translations_filename
        )
        if not (path.exists() and path.is_file()):
            raise FileNotFoundError(f'File does not exist: {path}')

        async with aiofiles.open(path) as json_file:
            file_content = json.loads(await json_file.read())

        translation_content = (
            file_content.get('filter', {})
            .get(translation_key, {})
            .get(entity_name.lower(), {})
        )

        return translation_content.get('title', entity_name)

    @staticmethod
    def define_email_recipients(payload: Dict[str, Any]) -> List[str]:
        """
        Define the recipients from the given payload.
        There can be a single recipient (str) or a list of recipients (List[str]) for bulk sending.
        """

        single_recipient = payload.pop('email', None)
        multiple_recipients = payload.pop('emails', None)

        if not any([single_recipient, multiple_recipients]):
            raise ValueError(
                'At least one email recipient must be provided in a payload'
            )

        return multiple_recipients or [single_recipient]
