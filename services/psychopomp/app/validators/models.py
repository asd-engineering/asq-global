"""
app.validators.models
"""

import enum
from typing import List, Optional

from pydantic import BaseModel


class EventName(enum.Enum):
    """
    Types of the system events.
    """

    NEW_MESSAGE_BOOKING_CHAT_HOST = 'new_message_booking_chat_host'
    NEW_MESSAGE_BOOKING_CHAT_GUEST = 'new_message_booking_chat_guest'
    NEW_MESSAGE_SPACE_CHAT_HOST = 'new_message_space_chat_host'
    NEW_MESSAGE_SPACE_CHAT_GUEST = 'new_message_space_chat_guest'
    NEW_MESSAGE_SUPPORT_CHAT_ADMIN = 'new_message_support_chat_admin'
    NEW_MESSAGE_SUPPORT_CHAT_USER = 'new_message_support_chat_user'
    NEW_MESSAGE_VENUE_CHAT_HOST = 'new_message_venue_chat_host'
    NEW_MESSAGE_VENUE_CHAT_GUEST = 'new_message_venue_chat_guest'


class ChatEventType(enum.Enum):
    """
    Types of the webhook events.
    """

    NEW_MESSAGE = 'message.new'


class ChannelType(enum.Enum):
    """
    Types of the chat channels.
    """

    BOOKING = 'booking'
    SPACE = 'space'
    SUPPORT = 'support'
    VENUE = 'venue'


class ChatAccountRoleType(enum.Enum):
    """
    Types of the chat account roles.
    """

    ADMIN = 'admin'
    CUSTOMER = 'customer'
    HOST = 'host'


class ChatUserModel(BaseModel):
    """
    Validation model for GetStream user object.
    """

    id: str
    role: str
    created_at: str
    updated_at: str
    banned: bool
    online: bool
    channel_unread_count: Optional[int] = None
    channel_last_read_at: Optional[str] = None
    total_unread_count: Optional[int] = None
    unread_channels: Optional[int] = None
    unread_count: Optional[int] = None
    account_id: Optional[int] = None
    account_role: Optional[ChatAccountRoleType] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    name: Optional[str] = None
    avatar_link: Optional[str] = None

    class Config:
        use_enum_values = True
        schema_extra = {
            'user': {
                'id': 'tommaso-52ec3a5f-e916-469f-bf54-b53b5247a4b0',
                'role': 'user',
                'account_role': 'host',
                'created_at': '2020-03-30T07:54:46.207332Z',
                'updated_at': '2020-03-30T07:54:46.207719Z',
                'banned': False,
                'online': False,
                'channel_unread_count': 0,
                'channel_last_read_at': '2020-03-30T07:54:46.270208768Z',
                'total_unread_count': 0,
                'unread_channels': 0,
                'unread_count': 0,
            }
        }


class ChatMessageModel(BaseModel):
    """
    Validation model for GetStream message object.
    """

    id: str
    text: str
    html: str
    type: str
    user: Optional[ChatUserModel]
    created_at: str
    updated_at: str

    class Config:
        schema_extra = {
            'message': {
                'id': '8bffc454-e1da-4d91-8b88-a87853dfb41c',
                'text': '67d61fa4-74b6-4e1a-bfe7-589d84b8215b',
                'html': '<p>67d61fa4-74b6-4e1a-bfe7-589d84b8215b</p>',
                'type': 'regular',
                'user': {
                    'id': 'tommaso-52ec3a5f-e916-469f-bf54-b53b5247a4b0',
                    'role': 'user',
                    'created_at': '2020-03-30T07:54:46.207332Z',
                    'updated_at': '2020-03-30T07:54:46.207719Z',
                    'banned': False,
                    'online': False,
                },
                'attachments': [],
                'latest_reactions': [],
                'own_reactions': [],
                'reaction_counts': None,
                'reaction_scores': {},
                'reply_count': 0,
                'created_at': '2020-03-30T07:54:46.277381Z',
                'updated_at': '2020-03-30T07:54:46.277382Z',
                'mentioned_users': [],
            }
        }


class ChannelMemberModel(BaseModel):
    """
    Validation model for chat channel member object.
    """

    user_id: str
    user: ChatUserModel

    class Config:
        schema_extra = {
            'user_id': 'tommaso-52ec3a5f-e916-469f-bf54-b53b5247a4b0',
            'user': {
                'id': 'tommaso-52ec3a5f-e916-469f-bf54-b53b5247a4b0',
                'role': 'user',
                'account_role': 'host',
                'created_at': '2020-03-30T07:54:46.207332Z',
                'updated_at': '2020-03-30T07:54:46.207719Z',
                'banned': False,
                'online': False,
                'channel_unread_count': 0,
                'channel_last_read_at': '2020-03-30T07:54:46.270208768Z',
                'total_unread_count': 0,
                'unread_channels': 0,
                'unread_count': 0,
            },
        }


class ChatEventModel(BaseModel):
    """
    Validation model for GetStream webhook event object.
    """

    type: str
    cid: Optional[str] = None
    message: Optional[ChatMessageModel] = None
    created_at: str
    members: Optional[List[ChannelMemberModel]] = None
    channel_type: ChannelType
    channel_id: str

    class Config:
        use_enum_values = True
        schema_extra = {
            'type': 'message.new',
            'cid': 'space:e09df9d4fff3adf1986c7f2121c8d3cc',
            'channel_id': 'e09df9d4fff3adf1986c7f2121c8d3cc',
            'channel_type': 'space',
            'message': {
                'id': '02588ff9-df82-4add-8cbc-5e54153e8582',
                'text': '1',
                'html': '<p>1</p>\n',
                'type': 'regular',
                'user': {
                    'id': '990644d7-dfc5-4c21-a05a-263c013d26d0',
                    'role': 'user',
                    'created_at': '2021-11-25T16:52:05.193113Z',
                    'updated_at': '2021-11-25T16:55:12.694125Z',
                    'last_active': '2021-11-25T16:52:05.193113Z',
                    'banned': False,
                    'online': True,
                    'avatar_link': 'https://lh3.googleusercontent.com/a-/AOh14GiwmK-9u-eZcsTMwJlLjMQdkp2oW17_iiQ=s96-c',
                    'email': 'john.doe@asq.global',
                    'name': 'John Doe',
                    'phone': '+1000000000',
                    'account_id': '1',
                    'account_role': 'customer',
                },
                'attachments': [],
                'latest_reactions': [],
                'own_reactions': [],
                'reaction_counts': {},
                'reaction_scores': {},
                'reply_count': 0,
                'cid': 'space:e09df9d4fff3adf1986c7f2121c8d3cc',
                'created_at': '2021-11-25T16:55:16.86Z',
                'updated_at': '2021-11-25T16:55:16.86Z',
                'shadowed': False,
                'mentioned_users': [],
                'silent': False,
                'pinned': False,
                'pinned_at': None,
                'pinned_by': None,
                'pin_expires': None,
                'space': {
                    'space_id': 6,
                    'space_name': 'Loetje aan de Amstel #401',
                    'venue_name': 'Loetje aan de Amstel',
                },
                'venue': None,
            },
            'user': {
                'id': '990644d7-dfc5-4c21-a05a-263c013d26d0',
                'role': 'user',
                'created_at': '2021-11-25T16:52:05.193113Z',
                'updated_at': '2021-11-25T16:55:12.694125Z',
                'last_active': '2021-11-25T16:52:05.193113Z',
                'banned': False,
                'online': True,
                'account_role': 'customer',
                'avatar_link': 'https://lh3.googleusercontent.com/a-/AOh14GiwmK-9u-eZ8K8iei6LjMQdkp2oW17_iiQ=s96-c',
                'email': 'john.doe@asq.global',
                'total_unread_count': 0,
                'unread_channels': 0,
                'phone': '+1000000000',
                'channel_unread_count': 0,
                'channel_last_read_at': '2021-11-25T16:55:12.812909568Z',
                'name': 'John Doe',
                'account_id': '1',
                'unread_count': 0,
            },
            'watcher_count': 1,
            'created_at': '2021-11-25T16:55:16.873814606Z',
            'members': [
                {
                    'user_id': '990644d7-dfc5-4c21-a05a-263c013d26d0',
                    'user': {
                        'id': '990644d7-dfc5-4c21-a05a-263c013d26d0',
                        'role': 'user',
                        'created_at': '2021-11-25T16:52:05.193113Z',
                        'updated_at': '2021-11-25T16:55:12.694125Z',
                        'last_active': '2021-11-25T16:52:05.193113Z',
                        'banned': False,
                        'online': True,
                        'account_id': '1',
                        'channel_unread_count': 0,
                        'channel_last_read_at': '2021-11-25T16:55:12.812909568Z',
                        'total_unread_count': 0,
                        'unread_count': 0,
                        'account_role': 'customer',
                        'name': 'John Doe',
                        'phone': '+10000000000',
                        'avatar_link': 'https://lh3.googleusercontent.com/a-/AOh14GiwmK-9u-eZ8K8iei6cjMQdkp2oW17_iiQ=s96-c',
                        'email': 'john.doe@asq.global',
                        'unread_channels': 0,
                    },
                    'created_at': '2021-11-25T16:55:12.803607Z',
                    'updated_at': '0001-01-01T00:00:00Z',
                    'banned': False,
                    'shadow_banned': False,
                    'role': 'owner',
                    'channel_role': 'channel_member',
                },
                {
                    'user_id': 'a2435f7b-8ce6-4fc1-83b2-dca311eea54e',
                    'user': {
                        'id': 'a2435f7b-8ce6-4fc1-83b2-dca311eea54e',
                        'role': 'user',
                        'created_at': '2021-11-25T16:55:12.691502Z',
                        'updated_at': '2021-11-25T16:55:12.691502Z',
                        'banned': False,
                        'online': False,
                        'channel_last_read_at': '2021-11-25T16:55:12.814182912Z',
                        'total_unread_count': 1,
                        'unread_channels': 1,
                        'unread_count': 1,
                        'name': 'Billie Jean',
                        'phone': None,
                        'account_id': '2',
                        'account_role': 'host',
                        'avatar_link': 'https://ik.imagekit.io/asq-global/examples/account/2_oeu5dMy8n.jpg',
                        'email': 'billie.jean@asq.global',
                        'channel_unread_count': 1,
                    },
                    'created_at': '2021-11-25T16:55:12.803607Z',
                    'updated_at': '0001-01-01T00:00:00Z',
                    'banned': False,
                    'shadow_banned': False,
                    'role': 'member',
                    'channel_role': 'channel_member',
                },
            ],
        }
