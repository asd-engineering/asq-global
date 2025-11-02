"""
app.routers.before_message_sent
"""

import http
from typing import Any, Dict

import httpx
from fastapi import APIRouter, Request, BackgroundTasks
from starlette.responses import JSONResponse

# from app.helpers.put_masks import put_masks
from app.logger import logger
from app.settings import settings, ENV, Environment
from app.validators.models import ChannelType
from app.validators.request_signature import is_request_signature_valid

router = APIRouter(
    prefix='/moderate',
    tags=['moderation'],
    responses={http.HTTPStatus.NOT_FOUND: {'description': 'Not found'}},
)


@router.post('/', status_code=http.HTTPStatus.OK)
async def before_message_sent_webhook(
    request: Request, background_tasks: BackgroundTasks
):
    """
    Route in charge of receiving the POST request from the Stream Chat API before the message is sent to the channel.
    """

    # verify GetStream request signature
    is_request_valid, webhook_id = await is_request_signature_valid(request)
    if not is_request_valid:
        return JSONResponse(
            content={
                'message': f'Request signature verification failed for webhook {webhook_id}'
            },
            status_code=401,
        )

    request_body = await request.json()
    message = request_body.get('message', {})
    message_text = message.get('text', '')
    channel = request_body.get('channel', {})
    channel_type = channel.get('type')

    if not settings.MOCK_ZAPIER_ANALYTICS:
        # send analytics webhook
        try:
            background_tasks.add_task(_send_analytics, request_body)
        except Exception as exc:
            logger.warning('Analytics sending failed.')
            logger.warning(str(exc))

    if (
        not message
        or not message_text
        or channel_type
        not in (
            ChannelType.SPACE.value,
            ChannelType.VENUE.value,
        )
    ):
        return request_body

    """
    TODO: Masking doesn't work properly, need to fix it
    It masks all numbers that users write, even if it's a house number or a date.

    try:
        # Put masks over the sensitive information
        message_text = put_masks(message_text)
        message['text'] = message_text
        request_body['message'] = message
    except Exception as exc:
        logger.error(exc)
        return request_body
    """

    return request_body


async def _send_analytics(payload: Dict[str, Any]) -> None:
    """
    Send analytics to Zapier when any of the users tried to share sensitive private information.
    """

    message = payload.get('message') or {}
    sender = payload.get('user') or {}
    channel = payload.get('channel') or {}
    space = channel.get('space') if channel else {}
    venue = channel.get('venue') if channel else {}
    booking = channel.get('booking') if channel else {}

    updated_payload = {
        'booking_id': booking.get('booking_id', '') if booking else '',
        'channel_id': channel.get('id') if channel else '',
        'channel_type': channel.get('type') if channel else '',
        'message_id': message.get('id', '') if message else '',
        'message_text': message.get('text', '') if message else '',
        'sender_account_id': sender.get('account_id', '') if sender else '',
        'sender_email': sender.get('email', '') if sender else '',
        'sender_name': sender.get('name', '') if sender else '',
        'sender_phone': sender.get('phone', '') if sender else '',
        'sender_role': sender.get('account_role', '') if sender else '',
        'space_name': space.get('space_name', '') if space else '',
        'venue_name': space.get('venue_name', '')
        if space
        else '' or venue.get('venue_name', '')
        if venue
        else '',
    }

    async with httpx.AsyncClient() as client:
        await client.post(
            url=settings.ZAPIER_WEBHOOK_URL,
            json={
                'env': 'PRODUCTION' if ENV == Environment.PRODUCTION else 'DEVELOP',
                'event_type': 'new_chat_message',
                'chat': updated_payload,
            },
        )
        logger.info('Analytics reported.')
