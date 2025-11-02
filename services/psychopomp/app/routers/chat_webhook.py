"""
app.routers.chat_webhook
"""

import http
import time

from aioredis.client import Redis
from fastapi import APIRouter, Request, BackgroundTasks
from pydantic import ValidationError
from starlette.responses import JSONResponse

from app.logger import logger
from app.settings import settings
from app.validators.models import ChatEventModel, ChatEventType
from app.validators.request_signature import is_request_signature_valid

router = APIRouter(
    prefix='/chat',
    tags=['chat'],
    responses={http.HTTPStatus.NOT_FOUND: {'description': 'Not found'}},
)


@router.post('/', status_code=http.HTTPStatus.OK)
async def chat_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Route in charge of receiving the POST request from the Stream Chat API webhook.

    The payload of the webhook gets parsed by the ChatEventModel, serialized and saved to Redis.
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
    # for v1 process only webhooks from chat events and decline the rest
    try:
        event = ChatEventModel.parse_obj(request_body)
    except ValidationError:
        return {'result': 'OK'}

    # process only events with type `message.new`
    event_type = event.type
    if event_type != ChatEventType.NEW_MESSAGE.value:
        return {'result': 'OK'}

    # save event to Redis (use background task)
    cache = request.app.redis
    background_tasks.add_task(_cache_event, cache, event)

    return event.dict()


async def _cache_event(
    cache: Redis, event: ChatEventModel, delay: int = settings.POLLING_DELAY
) -> None:
    """
    Save incoming chat event to Redis.

    Steps:
    1. The event object gets serialized with the pydantic model native `json` method.
    2. The serialized event then gets saved to Redis.
       The saved event has an assigned score by which it will be fetched and sorted later. The score is a UNIX
       timestamp of the date when the event was saved to cache plus the delay in seconds.
       Example: 1637226014.62308 + 180 = 1637226194.62308 <-- event score
    """

    # serialize event object
    serialized_event = event.json()

    # save event object to Redis with the score assigned
    score = time.time() + delay
    logger.debug(f'Caching event with score {score}')
    await cache.zadd(settings.SCORED_CHAT_EVENTS_KEY, {serialized_event: score})
