"""
app.jobs
"""

import hashlib
import json
import time
from asyncio import sleep
from typing import List, Tuple, Any, Dict, Optional

from aioredis.client import Redis
from fastapi import FastAPI
from nats.aio.client import Client
from stream_chat import StreamChatAsync

from app.helpers.event_tree import EventTree
from app.logger import logger
from app.nats_node.node import NatsEventType
from app.settings import settings
from app.validators.models import (
    ChatEventModel,
    EventName,
    ChannelType,
    ChatAccountRoleType,
)


class EventSender:
    """
    Class in charge of polling Redis for the pending events and sending email tasks to the Message Engine.
    """

    _app: FastAPI
    _cache: Redis
    _nats: Client

    def __init__(self, app: FastAPI) -> None:
        self._app = app
        self._cache = self._app.redis if hasattr(app, 'redis') else None  # type: ignore
        self._nats = self._app.nats if hasattr(app, 'nats') else None  # type: ignore

    async def poll(self, interval: int = settings.POLLING_DELAY) -> None:
        """
        Background job for aiojobs responsible for polling Redis about the events with matching parameters and
        triggering the Message Engine socket based on the fetched events. Runs in the endless loop with the sleeping
        interval (either default or provided).

        Main steps:
        1. Get score for the current scoring loop. Score is a current UNIX timestamp.
        2. Get all matching events from Redis.
        3. Create a payload for Message Engine.
        4. Send Message Engine tasks and save email tokens to Redis.
        5. Remove processed events from Redis.
        6. Sleep until the next scoring loop and start again from 1.
        """

        if not self._cache or not self._nats:
            logger.warning(
                'No Redis or Message Engine connection found. Will not send any messages'
            )
            return

        min_score = 0
        while True:
            # Get the specified range of elements
            current_poll_score = (
                time.time()
            )  # get all events with score lower or equal to the score of the current poll

            try:
                scored_events: List[Tuple[str, str]] = await self._cache.zrangebyscore(
                    name=settings.SCORED_CHAT_EVENTS_KEY,
                    min=min_score,
                    max=current_poll_score,
                    withscores=True,
                )
            except Exception as exc:
                logger.warning(f'Redis polling failed: {str(exc)}')
                break

            if not scored_events:
                logger.info(
                    f'No matching events found under the score {current_poll_score}, continue polling...'
                )
            else:
                try:
                    await self.send_events(scored_events)
                except Exception as exc:
                    logger.warning(f'Events delivery failed: {str(exc)}')

                try:
                    await self.remove_events(current_poll_score)
                except Exception as exc:
                    logger.warning(f'Events removing failed: {str(exc)}')

            logger.debug(f'Sleeping for {interval} seconds... Zzzzzz...')
            await sleep(interval)

    async def remove_events(self, max_score: float) -> None:
        """
        Remove events from Redis which have a score less or equal to the provided one.

        Example:
             provided score - 1637247449.4096084
             events in Redis - [1637247325.1056214, 1637247449.4096084, 1637247557.7092367]
        Only first and second events will be deleted because they have score <= 1637247449.4096084.
        The third event will stay in Redis until the next scoring loop.
        """

        logger.debug('Removing events from Redis...')

        await self._cache.zremrangebyscore(
            name=settings.SCORED_CHAT_EVENTS_KEY,
            min=0,
            max=max_score,
        )

    async def _build_context(self, scored_events: List[Tuple[str, str]]) -> EventTree:
        """
        Build a tree with the events context to be sent.

        Context example:

        recipients: {
            1: {
                'senders': {
                    2: {
                        'messages': [
                            {
                                'text': 'Message 1>',
                                'message_id': '83e7a9bb-d281-4601-b58a-1f01994a2c7b',
                                'date': '2021-11-18T14:54:29.054Z',
                                'chat_id': '6c179121e42fb4fe2ae0a28751122fee',
                                'event_type': 'space',
                                'space_name': 'The Kerk #123',
                                'venue_name': 'The Kerk',
                                'booking_id': None,
                                'booking_date': None,

                            }
                        ],
                        'sender_name': 'John',
                        'sender_avatar': 'https://imagekit.io/i5372tkshgs.jpg',
                        'sender_phone': '+100000000',
                        'unread_count': 1,
                    },
                    16: {
                        'messages': [
                            {
                                'text': 'Message 2>',
                                'message_id': '83e7a9bb-d281-4601-b58a-1f01994a2c7c',
                                'date': '2021-11-18T14:54:31.054Z',
                                'chat_id': '6c179121e42fb4fe2ae0a28751122fee',
                                'event_type': 'booking',
                                'space_name': 'The Kerk #122',
                                'venue_name': 'The Kerk',
                                'booking_id': 1,
                                'booking_date': '2021-11-21 13:00',
                            }
                        ],
                        'sender_name': 'George',
                        'sender_avatar': 'https://imagekit.io/i5372tkshgs.jpg',
                        'sender_phone': '+100000000',
                        'unread_count': 1,
                    }
                },
                'email_token': '92fd3a1b5',
                'recipient_name': 'Billie',
                'recipient_email': 'billie@asq.global',
                'recipient_phone': '+380500000000',
                'recipient_role': 'host'
            },
            167: {
                'senders': {
                    11: {
                        'messages': [
                            {
                                'text': 'Message 3>',
                                'message_id': '83e7a9bb-d281-4601-b58a-1f01994a2c7d',
                                'date': '2021-11-19T14:54:29.054Z',
                                'chat_id': '6c179121e42fb4fe2ae0a28751122ghj',
                                'event_type': 'venue',
                                'space_name': 'The Kerk #123',
                                'space_name': 'The Kerk #122',
                                'venue_name': 'The Kerk',
                                'booking_id': None,
                                'booking_date': None,
                            },
                            {
                                'text': 'Message 4>',
                                'message_id': '83e7a9bb-d281-4601-b58a-1f01994a2c7p',
                                'date': '2021-11-19T14:55:29.054Z',
                                'chat_id': '6c179121e42fb4fe2ae0a28751122ghj',
                                'event_type': 'venue',
                                'space_name': 'The Kerk #123',
                                'space_name': 'The Kerk #122',
                                'venue_name': 'The Kerk',
                                'booking_id': None,
                                'booking_date': None,
                            }
                        ],
                        'sender_name': 'Kelvin',
                        'sender_avatar': 'https://imagekit.io/adadaddddd.jpg',
                        'sender_phone': '+100000000',
                        'unread_count': 2,
                    },
                },
                'email_token': '35cv1x8k4',
                'recipient_name': 'Rene',
                'recipient_email': 'rene@asq.global',
                'recipient_phone': '+380500000000',
                'recipient_role': 'guest'
            }
        }

        Sending rules:
        1. Messages are sent only to offline users.
        2. Messages are not sent to the users with the same role as a sender. I.e., if the sender is admin, the email
           will not be sent to other admins in the same chat (only regular offline users will receive it). Or if the
           sender is a host, the email will be sent only to offline guests but not other offline team members.
        """

        recipients = EventTree(key_defaults={'messages': list, 'unread_count': int})

        for scored_event, _ in scored_events:
            # parse events using pydantic model
            deserialized_event = ChatEventModel.parse_raw(scored_event.encode())
            chat_id = deserialized_event.channel_id
            chat_type: str = deserialized_event.channel_type  # type: ignore

            try:
                chat_details = await self._get_chat_details(chat_type, chat_id)
            except Exception as exc:
                logger.warning(
                    f'Chat details fetching failed: {str(exc)}. Email will not be sent.'
                )
                continue  # proceed with the next event

            booking_details = chat_details['channel'].get('booking') or {}
            space_details = chat_details['channel'].get('space') or {}
            venue_details = chat_details['channel'].get('venue') or {}
            message = deserialized_event.message
            if not message:
                return recipients

            # get chat members (participants, including the sender)
            chat_members = deserialized_event.members
            if not chat_members:
                return recipients

            # get sender object
            sender = (
                deserialized_event.message.user if deserialized_event.message else None
            )
            if not sender:
                return recipients

            for member in chat_members:
                account_id = member.user.account_id
                # TODO: uncomment next line to enable recipients filter by the online status
                # is_user_online = member.user.online
                is_current_member_sender = account_id == sender.account_id
                has_same_role_as_sender = (
                    member.user.account_role == sender.account_role
                )
                # filter out the sender from the recipients list
                # and filter out users who are online
                if (
                    not is_current_member_sender
                    # TODO: uncomment next line to enable recipients filter by the online status
                    # and not is_user_online
                    and not has_same_role_as_sender
                ):
                    email_token = (
                        self._generate_email_token(account_id) if account_id else ''
                    )

                    if event_name := self._define_event_name(deserialized_event):
                        recipients[account_id]['senders'][sender.account_id][
                            'messages'
                        ].append(
                            {
                                'text': message.text,
                                'message_id': message.id,
                                'date': message.created_at,
                                'chat_id': chat_id,
                                'event_type': event_name,
                                'booking_id': booking_details.get('booking_id'),
                                'booking_date': booking_details.get('booking_date'),
                                'space_name': space_details.get('space_name'),
                                'venue_name': (
                                    space_details.get('venue_name')
                                    or venue_details.get('venue_name')
                                    or booking_details.get('venue_name')
                                ),
                            }
                        )
                        recipients[account_id]['senders'][sender.account_id].update(
                            {
                                'sender_name': sender.name,
                                'sender_phone': sender.phone,
                                'sender_avatar': sender.avatar_link,
                                'unread_count': len(
                                    recipients[account_id]['senders'][
                                        sender.account_id
                                    ]['messages']
                                ),
                            }
                        )
                        recipients[account_id].update(
                            {
                                'email_token': email_token,
                                'recipient_name': member.user.name,
                                'recipient_email': member.user.email,
                                'recipient_phone': member.user.phone,
                                'recipient_role': member.user.account_role,
                            }
                        )
                    else:
                        logger.warning('Event name is not generated. Skipping...')

        return recipients

    def _define_event_name(self, event: ChatEventModel) -> Optional[EventName]:
        """
        Get task name depending on the chat type and sender role.
        """

        channel_type = event.channel_type
        event_name = None

        if event.message and event.message.user and event.message.user.account_role:
            sender_role = event.message.user.account_role
        else:
            return event_name

        if channel_type == ChannelType.SPACE.value:
            event_name = self._setup_space_event(sender_role)
        elif channel_type == ChannelType.VENUE.value:
            event_name = self._setup_venue_event(sender_role)
        elif channel_type == ChannelType.BOOKING.value:
            event_name = self._setup_booking_event(sender_role)
        elif channel_type == ChannelType.SUPPORT.value:
            event_name = self._setup_support_event(sender_role)

        return event_name

    @staticmethod
    def _setup_booking_event(sender_role: ChatAccountRoleType) -> Optional[EventName]:
        """
        Pick booking chat event name depending on the sender role.
        """

        event_name = None
        if sender_role == ChatAccountRoleType.HOST.value:
            event_name = EventName.NEW_MESSAGE_BOOKING_CHAT_GUEST
        elif sender_role == ChatAccountRoleType.CUSTOMER.value:
            event_name = EventName.NEW_MESSAGE_BOOKING_CHAT_HOST
        return event_name

    @staticmethod
    def _setup_space_event(sender_role: ChatAccountRoleType) -> Optional[EventName]:
        """
        Pick space chat event name depending on the sender role.
        """

        event_name = None
        if sender_role == ChatAccountRoleType.HOST.value:
            event_name = EventName.NEW_MESSAGE_SPACE_CHAT_GUEST
        elif sender_role == ChatAccountRoleType.CUSTOMER.value:
            event_name = EventName.NEW_MESSAGE_SPACE_CHAT_HOST
        return event_name

    @staticmethod
    def _setup_support_event(sender_role: ChatAccountRoleType) -> Optional[EventName]:
        """
        Pick support chat event name depending on the sender role.
        """

        event_name = None
        if sender_role in (
            ChatAccountRoleType.CUSTOMER.value,
            ChatAccountRoleType.HOST.value,
        ):
            event_name = EventName.NEW_MESSAGE_SUPPORT_CHAT_ADMIN
        elif sender_role == ChatAccountRoleType.ADMIN.value:
            event_name = EventName.NEW_MESSAGE_SUPPORT_CHAT_USER
        return event_name

    @staticmethod
    def _setup_venue_event(sender_role: ChatAccountRoleType) -> Optional[EventName]:
        """
        Pick venue chat event name depending on the sender role.
        """

        event_name = None
        if sender_role == ChatAccountRoleType.HOST.value:
            event_name = EventName.NEW_MESSAGE_VENUE_CHAT_GUEST
        elif sender_role == ChatAccountRoleType.CUSTOMER.value:
            event_name = EventName.NEW_MESSAGE_VENUE_CHAT_HOST
        return event_name

    @staticmethod
    async def _get_chat_details(chat_type: str, chat_id: str) -> Dict[str, Any]:
        """
        Get chat details using the chat CLI.
        """

        async with StreamChatAsync(
            api_key=settings.STREAM_CHAT_API_KEY,
            api_secret=settings.STREAM_CHAT_API_SECRET,
        ) as chat_client:
            channel = chat_client.channel(
                channel_type=chat_type,
                channel_id=chat_id,
            )
            details: Dict[str, Any] = await channel.query()
            return details

    async def send_events(self, scored_events: List[Tuple[str, str]]) -> None:
        """
        Uses EventTree context to create a task message and send it to Message Engine.
        Also saves generated user email tokens to Redis.
        """

        context = await self._build_context(scored_events)

        for account_id_as_str, recipient_details in context.items():
            account_id: int = int(account_id_as_str)
            email_token = recipient_details['email_token']

            # save email token to Redis
            await self._cache_email_token(email_token, account_id)

            for _, sender_details in recipient_details['senders'].items():
                last_message = sender_details['messages'][-1]
                email_task = {
                    'task': 'send_email',
                    'task_args': (),
                    'task_kwargs': {
                        'event_name': last_message['event_type'].value,
                        'payload': {
                            'name': recipient_details['recipient_name'],
                            'locale': 'NL',  # TODO: Do we need email localization in the future?
                            'email': recipient_details['recipient_email'],
                            'email_token': email_token,
                            'chat_id': last_message['chat_id'],
                            'space_name': last_message['space_name'],
                            'venue_name': last_message['venue_name'],
                            'message_date': last_message['date'],
                            'sender_name': sender_details['sender_name'],
                            'sender_avatar': sender_details['sender_avatar'],
                            'sender_phone': sender_details['sender_phone'],
                            'unread_messages': int(sender_details['unread_count']) - 1,
                            'message': last_message['text'],
                            'booking_id': last_message['booking_id'],
                            'booking_date': last_message['booking_date'],
                            'utm_tags': {
                                'utm_campaign': 'new_chat_message_email',
                                'utm_id': 'new_chat_message_email',
                                'utm_medium': 'email',
                                'utm_source': recipient_details['recipient_role'],
                            },
                        },
                    },
                }
                await self._nats.publish(
                    str(NatsEventType.MESSAGE_JOB.value),
                    json.dumps(email_task).encode(),
                )
                logger.debug('Sending email...')
                logger.debug(email_task)

                if recipient_details['recipient_phone']:
                    sms_task = {
                        'task': 'send_sms',
                        'task_args': (),
                        'task_kwargs': {
                            'event_name': last_message['event_type'].value,
                            'payload': {
                                'locale': 'NL',  # TODO: Do we need email localization in the future?
                                'phone': recipient_details['recipient_phone'],
                                'venue_name': last_message['venue_name'],
                                'sender_name': sender_details['sender_name'],
                            },
                        },
                    }
                    await self._nats.publish(
                        str(NatsEventType.MESSAGE_JOB.value),
                        json.dumps(sms_task).encode(),
                    )
                    logger.debug('Sending SMS...')
                    logger.debug(sms_task)

    async def _cache_email_token(self, token: str, account_id: int) -> None:
        """
        Save email token to Redis.
        """

        auth_token_info = {'account_id': account_id}

        # set token to Redis
        await self._cache.set(
            f'email_token:{token}',
            json.dumps(auth_token_info),
        )  # TODO: Needs refactoring. Each message in chat channel creates new email tokens for all the recipients
        await self._cache.expire(
            f'email_token:{token}',
            settings.EMAIL_AUTH_TOKEN_LIFETIME,
        )

    @staticmethod
    def _generate_email_token(account_id: int) -> str:
        """
        Generate short token for email authentication. Is a 9-symbol slice of sha512 containing current UNIX timestamp
        and user account ID.

        Example of the token: ed0dd2ff7.
        """

        return hashlib.sha512(f'{account_id}:{time.time()}'.encode()).hexdigest()[:9]
