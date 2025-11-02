"""
nats_node.services.sms_client
"""

import aiohttp

from base import settings
from base.logging import logger


class SpryngClient:
    def __init__(self, api_key=settings.SPRYNGSMS_API_KEY, route='1496'):
        self.api_key = api_key
        self.base_url = settings.SPRYNGSMS_API_URL
        self.sender = settings.SMS_SENDER
        self.route = route

    async def message(self, recipients: list, message: str):
        headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}',
        }
        json = {
            'body': message,
            'encoding': 'unicode',
            'originator': self.sender,
            'recipients': recipients,
            'route': self.route,
        }
        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.post(
                f'{self.base_url}/messages?with[]=recipients', json=json
            ) as resp:
                logger.info(resp.status)
                resp_text = await resp.text()
                logger.info(resp_text)
