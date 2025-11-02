"""
app.validators.request_signature
"""

import hashlib
import hmac
from typing import Optional, Tuple

from fastapi import Request

from app.settings import settings


async def is_request_signature_valid(request: Request) -> Tuple[bool, Optional[str]]:
    """
    Request headers and signature verification for the GetStream APi webhook.
    https://getstream.io/chat/docs/react/webhooks_overview/?language=python.

    Signature header example:
    X-Signature	23a4a9f525aa0edcae06c1e8223a2e1ee392b56a54c2448f8c1c9c8fba104271

    Key header example:
    X-Api-Key	jahar5heznss

    Webhook ID header example:
    X-Webhook-Id	e1747b3b-d16e-49c8-bd4a-0d8785b03317
    """

    request_api_key = request.headers.get('X-API-KEY')
    request_signature = request.headers.get('X-SIGNATURE')
    request_webhook_id = request.headers.get('X-WEBHOOK-ID')
    request_body = await request.body()

    expected_signature = hmac.new(
        key=settings.STREAM_CHAT_API_SECRET.encode(),
        msg=request_body,
        digestmod=hashlib.sha256,
    ).hexdigest()

    return (
        all(
            [
                request_signature == expected_signature,
                request_api_key == str(settings.STREAM_CHAT_API_KEY),
            ]
        ),
        request_webhook_id,
    )


"""
Example of the Webhook URL request from GetStream.
https://getstream.io/chat/docs/react/webhook_events/?language=js

{
   "type":"message.new",
   "cid":"messaging:fun-d5f396e3-fbaf-469c-9b45-8837b4f75baa",
   "message":{
      "id":"8bffc454-e1da-4d91-8b88-a87853dfb41c",
      "text":"67d61fa4-74b6-4e1a-bfe7-589d84b8215b",
      "html":"<p>67d61fa4-74b6-4e1a-bfe7-589d84b8215b</p>",
      "type":"regular",
      "user":{
         "id":"tommaso-52ec3a5f-e916-469f-bf54-b53b5247a4b0",
         "role":"user",
         "created_at":"2020-03-30T07:54:46.207332Z",
         "updated_at":"2020-03-30T07:54:46.207719Z",
         "banned":false,
         "online":false
      },
      "attachments":[],
      "latest_reactions":[],
      "own_reactions":[],
      "reaction_counts":null,
      "reaction_scores":{},
      "reply_count":0,
      "created_at":"2020-03-30T07:54:46.277381Z",
      "updated_at":"2020-03-30T07:54:46.277382Z",
      "mentioned_users":[]
   },
   "user":{
      "id":"tommaso-52ec3a5f-e916-469f-bf54-b53b5247a4b0",
      "role":"user",
      "created_at":"2020-03-30T07:54:46.207332Z",
      "updated_at":"2020-03-30T07:54:46.207719Z",
      "banned":false,
      "online":false,
      "channel_unread_count":0,
      "channel_last_read_at":"2020-03-30T07:54:46.270208768Z",
      "total_unread_count":0,
      "unread_channels":0,
      "unread_count":0
   },
   "created_at":"2020-03-30T07:54:46.295138Z",
   "members":[
      {
         "user_id":"thierry-735d0d44-8bf1-40df-81db-fa83363ac790",
         "user":[
            "Object"
         ],
         "created_at":"2020-03-30T07:54:46.255628Z",
         "updated_at":"2020-03-30T07:54:46.255628Z"
      },
      {
         "user_id":"tommaso-52ec3a5f-e916-469f-bf54-b53b5247a4b0",
         "user":[
            "Object"
         ],
         "created_at":"2020-03-30T07:54:46.256118Z",
         "updated_at":"2020-03-30T07:54:46.256118Z"
      }
   ],
   "channel_type":"messaging",
   "channel_id":"fun-d5f396e3-fbaf-469c-9b45-8837b4f75baa"
}
"""

"""
Example of the Presend Message Hook URL request from GetStream.
{
    'message': {
        'id': '89c489bb-817b-4c91-b116-cc151b1e24cf',
        'text': '1 retry',
        'html': '',
        'type': 'regular',
        'user': None,
        'attachments': [],
        'latest_reactions': [],
        'own_reactions': [],
        'reaction_counts': None,
        'reaction_scores': None,
        'reply_count': 0,
        'cid': 'space:9a43458d3cee4656a63705697ea5999d',
        'created_at': '0001-01-01T00:00:00Z',
        'updated_at': '0001-01-01T00:00:00Z',
        'shadowed': False,
        'mentioned_users': [],
        'silent': False,
        'pinned': False,
        'pinned_at': None,
        'pinned_by': None,
        'pin_expires': None
    },
    'user': {
        'id': '1954f2bc-3f96-439d-818f-86455127ebce',
        'role': 'user',
        'created_at': '2022-07-26T08:08:35.111135Z',
        'updated_at': '2022-07-26T08:09:46.120179Z',
        'last_active': '2022-07-26T08:09:44.126482Z',
        'banned': False,
        'online': True,
        'avatar_link': 'https://lh3.googleusercontent.com/a-/AFdZucpZ-WsOvqn8GUJdS10UVrJCP8wjr6kr6eUX4XTl5w=s96-c',
        'account_role': 'customer',
        'name': 'Oleksii Brechko',
        'email': 'aleksey.bre@gmail.com',
        'phone': '+380500000000',
        'account_id': '2140'
    },
    'channel': {
        'cid': 'space:9a43458d3cee4656a63705697ea5999d',
        'id': '9a43458d3cee4656a63705697ea5999d',
        'type': 'space',
        'last_message_at': '2022-07-26T08:10:23.29456Z',
        'created_by': {
            'id': '1954f2bc-3f96-439d-818f-86455127ebce',
            'role': 'user',
            'created_at': '2022-07-26T08:08:35.111135Z',
            'updated_at': '2022-07-26T08:09:46.120179Z',
            'last_active': '2022-07-26T08:09:44.126482Z',
            'banned': False,
            'online': True,
            'name': 'Oleksii Brechko',
            'email': 'aleksey.bre@gmail.com',
            'phone': '+380500000000',
            'account_id': '2140',
            'avatar_link': 'https://lh3.googleusercontent.com/a-/AFdZucpZ-WsOvqn8GUJdS10UVrJCP8wjr6kr6eUX4XTl5w=s96-c',
            'account_role': 'customer'
        },
        'created_at': '2022-07-26T08:09:46.357989Z',
        'updated_at': '2022-07-26T08:09:46.357989Z',
        'frozen': False,
        'disabled': False,
        'members': [
            {
                'user_id': '1954f2bc-3f96-439d-818f-86455127ebce',
                'user': {
                    'id': '1954f2bc-3f96-439d-818f-86455127ebce',
                    'role': 'user',
                    'created_at': '2022-07-26T08:08:35.111135Z',
                    'updated_at': '2022-07-26T08:09:46.120179Z',
                    'last_active': '2022-07-26T08:09:44.126482Z',
                    'banned': False,
                    'online': True,
                    'account_id': '2140',
                    'avatar_link': 'https://lh3.googleusercontent.com/a-/AFdZucpZ-WsOvqn8GUJdS10UVrJCP8wUX4XTl5w=s96-c',
                    'account_role': 'customer',
                    'name': 'Oleksii Brechko',
                    'email': 'aleksey.bre@gmail.com',
                    'phone': '+380500000000'
                },
                'created_at': '2022-07-26T08:09:46.361352Z',
                'updated_at': '2022-07-26T08:09:46.361352Z',
                'banned': False,
                'shadow_banned': False,
                'role': 'owner',
                'channel_role': 'channel_member'
            },
            {
                'user_id': '7b1e4b58-8cc1-419b-b084-97bd9dc63611',
                'user': {
                    'id': '7b1e4b58-8cc1-419b-b084-97bd9dc63611',
                    'role': 'user',
                    'created_at': '2022-07-26T08:09:07.763871Z',
                    'updated_at': '2022-07-26T08:09:46.11173Z',
                    'last_active': '2022-07-26T08:09:07.763871Z',
                    'banned': False,
                    'online': True,
                    'name': 'Alex Brechko',
                    'email': 'alex@asq.global',
                    'phone': None,
                    'account_id': '2141',
                    'avatar_link': 'https://lh3.googleusercontent.com/a/AItbvmkCKtyFofmb9OmXhWokRoy1rotX88sk4ND=s96-c',
                    'account_role': 'host'
                },
                'created_at': '2022-07-26T08:09:46.361352Z',
                'updated_at': '2022-07-26T08:09:46.361352Z',
                'banned': False,
                'shadow_banned': False,
                'role': 'member',
                'channel_role': 'channel_member'
            }
        ],
        'member_count': 2,
        'config': {
            'name': 'space',
            'typing_events': True,
            'read_events': True,
            'connect_events': True,
            'search': True,
            'reactions': True,
            'replies': True,
            'quotes': True,
            'mutes': True,
            'uploads': True,
            'url_enrichment': True,
            'custom_events': True,
            'push_notifications': True,
            'reminders': False,
            'message_retention': 'infinite',
            'max_message_length': 5000,
            'automod': 'disabled',
            'automod_behavior': 'flag',
            'blocklist_behavior': 'flag',
            'created_at': '2020-12-29T14:44:41.696277Z',
            'updated_at': '2020-12-29T14:44:41.696277Z',
            'commands': ['all']
        },
        'auto_translation_language': '',
        'name': 'Attractiecentrum Zoetermeer #1501',
        'space': {
            'space_id': 28,
            'space_name': 'Attractiecentrum Zoetermeer #1501',
            'venue_name': 'Attractiecentrum Zoetermeer'
        },
        'venue': None,
        'booking': None,
        'is_support': False
    }
}
"""
