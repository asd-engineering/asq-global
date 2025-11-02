"""
app.tests.test_jobs
"""

import json
import time

import pytest

from app.jobs import EventSender
from app.routers.chat_webhook import _cache_event
from app.server import app
from app.settings import settings
from app.tests.conftest import TEST_EMAIL_TOKEN
from app.validators.models import (
    ChannelType,
    EventName,
    ChatEventModel,
    ChatAccountRoleType,
    ChannelMemberModel,
)


@pytest.mark.asyncio
class TestEventSender:
    async def test_generate_email_token(self):
        sender = EventSender(app)

        generated_token = sender._generate_email_token(account_id=1)
        assert generated_token
        assert len(generated_token) == 9

    async def test_cache_email_token(self, mocked_redis):
        sender = EventSender(app)
        sender._cache = mocked_redis

        await sender._cache_email_token(token=TEST_EMAIL_TOKEN, account_id=1)
        token_from_cache = await mocked_redis.get(f'email_token:{TEST_EMAIL_TOKEN}')
        assert json.loads(token_from_cache) == {'account_id': 1}

    async def test_get_chat_details(self):
        sender = EventSender(app)

        chat_details = await sender._get_chat_details(
            str(ChannelType.SPACE.value), chat_id='12342865974593'
        )
        assert chat_details
        assert chat_details['channel']['space']
        assert chat_details['channel']['venue']
        assert chat_details['channel']['booking']

    @pytest.mark.parametrize(
        'test_case,expected_event_name',
        [
            ('space_chat_sender_customer', EventName.NEW_MESSAGE_SPACE_CHAT_HOST),
            ('space_chat_sender_host', EventName.NEW_MESSAGE_SPACE_CHAT_GUEST),
            ('venue_chat_sender_customer', EventName.NEW_MESSAGE_VENUE_CHAT_HOST),
            ('venue_chat_sender_host', EventName.NEW_MESSAGE_VENUE_CHAT_GUEST),
            ('booking_chat_sender_customer', EventName.NEW_MESSAGE_BOOKING_CHAT_HOST),
            ('booking_chat_sender_host', EventName.NEW_MESSAGE_BOOKING_CHAT_GUEST),
            ('support_chat_sender_user', EventName.NEW_MESSAGE_SUPPORT_CHAT_ADMIN),
            ('support_chat_sender_admin', EventName.NEW_MESSAGE_SUPPORT_CHAT_USER),
            ('unrecognized_chat_type', None),
        ],
    )
    async def test_define_event_name(
        self, new_chat_message, test_case, expected_event_name
    ):
        sender = EventSender(app)
        event = ChatEventModel.parse_obj(new_chat_message)

        if test_case == 'booking_chat_sender_customer':
            event.channel_type = ChannelType.BOOKING.value
            event.message.user.account_role = ChatAccountRoleType.CUSTOMER.value
        elif test_case == 'booking_chat_sender_host':
            event.channel_type = ChannelType.BOOKING.value
            event.message.user.account_role = ChatAccountRoleType.HOST.value
        elif test_case == 'space_chat_sender_host':
            event.message.user.account_role = ChatAccountRoleType.HOST.value
        elif test_case == 'support_chat_sender_admin':
            event.channel_type = ChannelType.SUPPORT.value
            event.message.user.account_role = ChatAccountRoleType.ADMIN.value
        elif test_case == 'support_chat_sender_user':
            event.channel_type = ChannelType.SUPPORT.value
            event.message.user.account_role = ChatAccountRoleType.CUSTOMER.value
        elif test_case == 'unrecognized_chat_type':
            event.channel_type = 'ROOM'

        elif test_case == 'venue_chat_sender_customer':
            event.channel_type = ChannelType.VENUE.value
            event.message.user.account_role = ChatAccountRoleType.CUSTOMER.value
        elif test_case == 'venue_chat_sender_host':
            event.channel_type = ChannelType.VENUE.value
            event.message.user.account_role = ChatAccountRoleType.HOST.value
        event_name = sender._define_event_name(event)
        assert event_name == expected_event_name

    async def test_remove_events(self, mocked_redis, new_chat_message):
        sender = EventSender(app)
        sender._cache = mocked_redis

        # cache event
        first_event = ChatEventModel.parse_obj(new_chat_message)
        await _cache_event(cache=mocked_redis, event=first_event)

        scored_events = await mocked_redis.zrangebyscore(
            name=settings.SCORED_CHAT_EVENTS_KEY,
            min=0,
            max=time.time() + settings.POLLING_DELAY,
            withscores=True,
        )
        assert scored_events

        # remove event
        await sender.remove_events(time.time() + settings.POLLING_DELAY)
        scored_events = await mocked_redis.zrangebyscore(
            name=settings.SCORED_CHAT_EVENTS_KEY,
            min=0,
            max=time.time() + settings.POLLING_DELAY,
            withscores=True,
        )
        assert not scored_events

    @staticmethod
    def _modify_event(test_case, event_json):
        event = ChatEventModel.parse_obj(event_json)

        if test_case in (
            'has_two_recipients_and_one_message',
            'has_two_recipients_and_two_messages_from_one_sender',
            'has_two_recipients_and_two_messages_from_different_senders',
        ):
            # add one more offline chat member
            event.members.append(
                ChannelMemberModel.parse_obj(
                    {
                        "user_id": "990644d7-dfc5-4c21-a05a-263c013d26d0",
                        "user": {
                            "id": "990644d7-dfc5-4c21-a05a-263c013d26d0",
                            "role": "user",
                            "created_at": "2021-11-25T16:52:05.193113Z",
                            "updated_at": "2021-11-25T16:55:12.694125Z",
                            "last_active": "2021-11-25T16:52:05.193113Z",
                            "banned": False,
                            "online": False,
                            "account_id": "3",
                            "channel_unread_count": 0,
                            "channel_last_read_at": "2021-11-25T16:55:12.812909568Z",
                            "total_unread_count": 0,
                            "unread_count": 0,
                            "account_role": "customer"
                            if test_case == 'has_the_same_role_as_sender'
                            else 'host',
                            "name": "Member Three",
                            "phone": "+10000000000",
                            "email": "member.three@asq.global",
                            "unread_channels": 0,
                        },
                        "created_at": "2021-11-25T16:55:12.803607Z",
                        "updated_at": "0001-01-01T00:00:00Z",
                        "banned": False,
                        "shadow_banned": False,
                        "role": "owner",
                        "channel_role": "channel_member",
                    }
                )
            )
        elif test_case == 'has_the_same_role_as_sender':
            event.members[1].user.account_role = 'customer'
        elif test_case == 'has_online_and_offline_recipients':
            event.members.append(  # add online user
                ChannelMemberModel.parse_obj(
                    {
                        "user_id": "990644d7-dfc5-4c21-a05a-263c013d26d0",
                        "user": {
                            "id": "990644d7-dfc5-4c21-a05a-263c013d26d0",
                            "role": "user",
                            "created_at": "2021-11-25T16:52:05.193113Z",
                            "updated_at": "2021-11-25T16:55:12.694125Z",
                            "last_active": "2021-11-25T16:52:05.193113Z",
                            "banned": False,
                            "online": True,
                            "account_id": "3",
                            "channel_unread_count": 0,
                            "channel_last_read_at": "2021-11-25T16:55:12.812909568Z",
                            "total_unread_count": 0,
                            "unread_count": 0,
                            "account_role": "host"
                            if test_case == 'has_the_same_role_as_sender'
                            else 'host',
                            "name": "Member Three",
                            "phone": "+10000000000",
                            "email": "member.three@asq.global",
                            "unread_channels": 0,
                        },
                        "created_at": "2021-11-25T16:55:12.803607Z",
                        "updated_at": "0001-01-01T00:00:00Z",
                        "banned": False,
                        "shadow_banned": False,
                        "role": "owner",
                        "channel_role": "channel_member",
                    }
                )
            )
        return event

    @staticmethod
    def _modify_second_event(test_case, event_json):
        event = ChatEventModel.parse_obj(event_json)

        if test_case == 'has_one_recipient_and_two_messages_from_one_sender':
            event.message.text = '2'
        elif test_case == 'has_one_recipient_and_two_messages_from_different_senders':
            event.message.user.account_id = '3'
        elif test_case == 'has_two_recipients_and_two_messages_from_one_sender':
            event.message.text = '2'
            event.members.append(
                ChannelMemberModel.parse_obj(
                    {
                        "user_id": "990644d7-dfc5-4c21-a05a-263c013d26d0",
                        "user": {
                            "id": "990644d7-dfc5-4c21-a05a-263c013d26d0",
                            "role": "user",
                            "created_at": "2021-11-25T16:52:05.193113Z",
                            "updated_at": "2021-11-25T16:55:12.694125Z",
                            "last_active": "2021-11-25T16:52:05.193113Z",
                            "banned": False,
                            "online": False,
                            "account_id": "3",
                            "channel_unread_count": 0,
                            "channel_last_read_at": "2021-11-25T16:55:12.812909568Z",
                            "total_unread_count": 0,
                            "unread_count": 0,
                            "account_role": "host",
                            "name": "Member Three",
                            "phone": "+10000000000",
                            "email": "member.three@asq.global",
                            "unread_channels": 0,
                        },
                        "created_at": "2021-11-25T16:55:12.803607Z",
                        "updated_at": "0001-01-01T00:00:00Z",
                        "banned": False,
                        "shadow_banned": False,
                        "role": "owner",
                        "channel_role": "channel_member",
                    }
                )
            )
        elif test_case == 'has_two_recipients_and_two_messages_from_different_senders':
            event.message.text = '2'
            event.members.append(
                ChannelMemberModel.parse_obj(
                    {
                        "user_id": "990644d7-dfc5-4c21-a05a-263c013d26d0",
                        "user": {
                            "id": "990644d7-dfc5-4c21-a05a-263c013d26d0",
                            "role": "user",
                            "created_at": "2021-11-25T16:52:05.193113Z",
                            "updated_at": "2021-11-25T16:55:12.694125Z",
                            "last_active": "2021-11-25T16:52:05.193113Z",
                            "banned": False,
                            "online": False,
                            "account_id": "3",
                            "channel_unread_count": 0,
                            "channel_last_read_at": "2021-11-25T16:55:12.812909568Z",
                            "total_unread_count": 0,
                            "unread_count": 0,
                            "account_role": "host",
                            "name": "Member Three",
                            "phone": "+10000000000",
                            "email": "member.three@asq.global",
                            "unread_channels": 0,
                        },
                        "created_at": "2021-11-25T16:55:12.803607Z",
                        "updated_at": "0001-01-01T00:00:00Z",
                        "banned": False,
                        "shadow_banned": False,
                        "role": "owner",
                        "channel_role": "channel_member",
                    }
                )
            )
            event.message.user.account_id = '4'
        return event

    @pytest.mark.parametrize(
        'test_case',
        [
            'has_one_recipient_and_one_message',
            'has_two_recipients_and_one_message',
            'has_one_recipient_and_two_messages_from_one_sender',
            'has_one_recipient_and_two_messages_from_different_senders',
            'has_two_recipients_and_two_messages_from_one_sender',
            'has_two_recipients_and_two_messages_from_different_senders',
            'has_the_same_role_as_sender',
            'has_online_and_offline_recipients',
        ],
    )
    async def test_build_context(self, mocked_redis, new_chat_message, test_case):
        sender = EventSender(app)
        sender._cache = mocked_redis

        # cache event
        event = self._modify_event(test_case, new_chat_message)
        await _cache_event(cache=mocked_redis, event=event)

        if test_case in (
            'has_one_recipient_and_two_messages_from_one_sender',
            'has_one_recipient_and_two_messages_from_different_senders',
            'has_two_recipients_and_two_messages_from_one_sender',
            'has_two_recipients_and_two_messages_from_different_senders',
        ):
            second_event = self._modify_second_event(test_case, new_chat_message)
            await _cache_event(cache=mocked_redis, event=second_event)

        # get scored event
        scored_events = await mocked_redis.zrangebyscore(
            name=settings.SCORED_CHAT_EVENTS_KEY,
            min=0,
            max=time.time() + settings.POLLING_DELAY,
            withscores=True,
        )
        assert scored_events

        scored_events[0] = str(scored_events[0][0], 'utf-8'), scored_events[0][1]
        if test_case in (
            'has_one_recipient_and_two_messages_from_one_sender',
            'has_one_recipient_and_two_messages_from_different_senders',
            'has_two_recipients_and_two_messages_from_one_sender',
            'has_two_recipients_and_two_messages_from_different_senders',
        ):
            scored_events[1] = str(scored_events[1][0], 'utf-8'), scored_events[1][1]
        tree = await sender._build_context(scored_events)

        if test_case == 'has_one_recipient_and_one_message':
            assert (
                tree[2]['recipient_name']
                == new_chat_message['members'][1]['user']['name']
            )
            assert (
                tree[2]['recipient_email']
                == new_chat_message['members'][1]['user']['email']
            )
            assert tree[2]['senders'][1]['unread_count'] == 1
            assert (
                tree[2]['senders'][1]['sender_name']
                == new_chat_message['message']['user']['name']
            )
            assert (
                tree[2]['senders'][1]['sender_phone']
                == new_chat_message['message']['user']['phone']
            )
            assert (
                tree[2]['senders'][1]['sender_avatar']
                == new_chat_message['message']['user']['avatar_link']
            )
            assert len(tree[2]['senders'][1]['messages']) == 1
        elif test_case == 'has_two_recipients_and_one_message':
            assert tree[2]
            assert tree[3]['recipient_name'] == 'Member Three'
            assert tree[3]['recipient_email'] == 'member.three@asq.global'
            assert tree[3]['senders'][1]['unread_count'] == 1
            assert (
                tree[3]['senders'][1]['sender_name']
                == new_chat_message['message']['user']['name']
            )
            assert (
                tree[3]['senders'][1]['sender_phone']
                == new_chat_message['message']['user']['phone']
            )
            assert (
                tree[3]['senders'][1]['sender_avatar']
                == new_chat_message['message']['user']['avatar_link']
            )
            assert len(tree[3]['senders'][1]['messages']) == 1
        elif test_case == 'has_one_recipient_and_two_messages_from_one_sender':
            assert tree[2]
            assert len(tree[2]['senders'][1]['messages']) == 2
            assert tree[2]['senders'][1]['unread_count'] == 2
        elif test_case == 'has_one_recipient_and_two_messages_from_different_senders':
            assert tree[2]
            assert tree[2]['senders'][1]
            assert tree[2]['senders'][1]['unread_count'] == 1
            assert tree[2]['senders'][3]
            assert tree[2]['senders'][3]['unread_count'] == 1
        elif test_case == 'has_two_recipients_and_two_messages_from_one_sender':
            assert tree[2]
            assert tree[3]
            assert tree[2]['senders'][1]
            assert tree[3]['senders'][1]
            assert len(tree[2]['senders'][1]['messages']) == 2
            assert tree[2]['senders'][1]['unread_count'] == 2
            assert len(tree[3]['senders'][1]['messages']) == 2
            assert tree[3]['senders'][1]['unread_count'] == 2
        elif test_case == 'has_two_recipients_and_two_messages_from_different_senders':
            assert tree[2]
            assert tree[3]
            assert tree[2]['senders'][1]
            assert tree[2]['senders'][4]
            assert tree[3]['senders'][1]
            assert tree[3]['senders'][4]
            assert len(tree[2]['senders'][1]['messages']) == 1
            assert tree[2]['senders'][1]['unread_count'] == 1
            assert len(tree[3]['senders'][1]['messages']) == 1
            assert tree[3]['senders'][1]['unread_count'] == 1
            assert len(tree[2]['senders'][4]['messages']) == 1
            assert tree[2]['senders'][4]['unread_count'] == 1
            assert len(tree[3]['senders'][4]['messages']) == 1
            assert tree[3]['senders'][4]['unread_count'] == 1
        elif test_case == 'has_online_and_offline_recipients':
            assert tree[2]
            assert tree[3]
        elif test_case == 'has_the_same_role_as_sender':
            assert not tree

    async def test_send_events(self, mocked_redis, mocked_nats, new_chat_message):
        sender = EventSender(app)
        sender._cache = mocked_redis
        sender._nats = mocked_nats
        event = ChatEventModel.parse_obj(new_chat_message)

        # cache event
        await _cache_event(cache=mocked_redis, event=event)

        # get scored event
        scored_events = await mocked_redis.zrangebyscore(
            name=settings.SCORED_CHAT_EVENTS_KEY,
            min=0,
            max=time.time() + settings.POLLING_DELAY,
            withscores=True,
        )
        assert scored_events

        scored_events[0] = str(scored_events[0][0], 'utf-8'), scored_events[0][1]

        await sender.send_events(scored_events)
