"""
backend.utils.exceptions
"""

import enum
import http
import traceback
import uuid
from typing import Any, Dict, Tuple, Optional, Union

from aiohttp import web
from aiohttp import web_exceptions
from pydantic import ValidationError
from tartiflette import TartifletteError

from backend.main import settings


def _handle_exceptions(
    exc: Union[Exception, TartifletteError]
) -> Tuple[Dict[str, Optional[str]], int]:
    """
    Exceptions response handler.
    Generate error response depending on the exception type.

    For Tartiflette errors the original exception is being used.
    https://tartiflette.io/docs/api/error-handling
    """

    original_exc = (
        exc.original_error if isinstance(exc, TartifletteError) else exc
    )
    error_uuid = uuid.uuid4()
    response = {
        'uuid': str(error_uuid),
        'error_type': ErrorTypes.GENERAL.value,
        'key': None,
        'entity': 'graphql' if isinstance(exc, TartifletteError) else 'system',
        'status_code': 200,
    }

    if isinstance(original_exc, BaseError):
        response = original_exc.response
    elif isinstance(original_exc, web_exceptions.HTTPNotFound):
        response['status_code'] = int(http.HTTPStatus.NOT_FOUND)
        response['entity'] = 'router'
        response['text'] = original_exc.text
    elif isinstance(original_exc, ValueError):
        response['error_type'] = ErrorTypes.VALIDATION.value
        response['status_code'] = int(http.HTTPStatus.BAD_REQUEST)
        response['entity'] = 'component'
        response['text'] = str(original_exc)
    elif isinstance(original_exc, ValidationError):
        response['status_code'] = int(http.HTTPStatus.BAD_REQUEST)
        response['error_type'] = ErrorTypes.VALIDATION.value
        response['entity'] = 'component'
        response['text'] = original_exc.errors  # type: ignore
    elif isinstance(original_exc, web_exceptions.HTTPMethodNotAllowed):
        response['status_code'] = int(http.HTTPStatus.METHOD_NOT_ALLOWED)
        response['error_type'] = ErrorTypes.SYSTEM.value
        response['entity'] = 'router'
        response['text'] = original_exc.text
    else:
        response['status_code'] = int(http.HTTPStatus.INTERNAL_SERVER_ERROR)
        response['error_type'] = ErrorTypes.SYSTEM.value
        response['text'] = str(exc)

    # Adds traceback information to the response object
    if settings.TRACEBACK_ENABLED and not isinstance(exc, TartifletteError):
        response.update({'traceback': traceback.format_exc()})

    return response, response['status_code']  # type: ignore


async def error_coercer(
    exc: TartifletteError, error: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Error response coercer for GraphQL errors response handling
    """

    response, _ = _handle_exceptions(exc)
    return response


async def error_response(exc: Exception) -> web.Response:
    """
    Error response constructor for aiohttp exceptions
    """

    response, status = _handle_exceptions(exc)
    return web.json_response(response, status=status)


async def errors_handling(
    errors: Dict[str, Any], entity: str, key: str, message: str
) -> Dict[str, Any]:
    """
    Handling errors for BaseError exceptions
    """
    _error = {
        'key': key,
        'message': message,
    }
    errors[entity] = _error
    return errors


class ErrorTypes(enum.Enum):
    """
    Error types
    """

    FIELD_VALIDATION = 'FIELD_VALIDATION'
    GENERAL = 'GENERAL'
    SYSTEM = 'SYSTEM'
    VALIDATION = 'VALIDATION'


class BaseError(web_exceptions.HTTPError):
    """
    Base error class for all exceptions
    """

    _uuid: uuid.UUID
    _status_code: Optional[int]
    _error_type: ErrorTypes
    _error_text: str
    _error_meta: Dict[str, Any]
    _error: Dict[str, Any]
    content_type: str = 'application/problem+json'

    def __init__(
        self,
        entity: str,
        error_type: ErrorTypes = ErrorTypes.GENERAL,
        error_key: Optional[str] = None,
        error_text: Optional[str] = None,
        error_meta: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Error class instance initialization.

        Unique UUID is set to each error to trace them moving from BE to FE and use analytics
        to trace issues from start to end.
        """

        self._error_type = error_type

        if error_text:
            self._error_text = error_text

        self._error_meta = error_meta or {}

        self._error = {
            'entity': entity,
            'key': error_key,
            'text': self._error_text,
            'meta': self._error_meta,
        }

        self._uuid = uuid.uuid4()
        super().__init__(
            text=str(self._error_type),
            headers=headers,
            content_type=self.content_type,
        )

    @property
    def response(self):
        """
        Error response to return
        """
        return {
            'uuid': str(self._uuid),
            'status_code': self._status_code,
            'error_type': self._error_type.value,
            **self._error,
        }


class MethodNotAllowedError(BaseError):
    """
    Bad method error handling
    """

    _status_code = http.HTTPStatus.METHOD_NOT_ALLOWED
    _error_text = 'Specified method is invalid for this resource'


class NotFoundError(BaseError):
    """
    Not found error handling
    """

    _status_code = http.HTTPStatus.NOT_FOUND
    _error_text = 'Object not found in the database'


class RecordCreatingError(BaseError):
    """
    Record creating error handling
    """

    _status_code = http.HTTPStatus.CONFLICT
    _error_text = 'Record can not be updated'


class RecordUpdatingError(BaseError):
    """
    Record updating error handling
    """

    _status_code = http.HTTPStatus.CONFLICT
    _error_text = 'Record can not be updated'


class RecordDeletingError(BaseError):
    """
    Record deleting error handling
    """

    _status_code = http.HTTPStatus.CONFLICT
    _error_text = 'Record can not be deleted'


class RecordReadingError(BaseError):
    """
    Record reading error handling
    """

    _status_code = http.HTTPStatus.CONFLICT
    _error_text = 'Record can not be fetched from the database'


class ApiPermissionError(BaseError):
    """
    Permission denied error handling
    """

    _status_code = http.HTTPStatus.UNAUTHORIZED
    _error_text = 'No permission -- see authorization schemes'


class ApiAccessError(BaseError):
    """
    Access forbidden error handling
    """

    _status_code = http.HTTPStatus.FORBIDDEN
    _error_text = 'Request forbidden -- authorization will not help'


class TooManyRequestsError(BaseError):
    """
    Too many requests error handling
    """

    _status_code = http.HTTPStatus.TOO_MANY_REQUESTS
    _error_text = 'The user has sent too many requests in a given amount of time ("rate limiting")'


class SQLLoadingError(BaseError):
    """
    SQL loading error handling
    """

    _status_code = http.HTTPStatus.INTERNAL_SERVER_ERROR
    _error_text = 'SQL rendering failed'


class GQLLoadingError(BaseError):
    """
    GQL loading error handling
    """

    _status_code = http.HTTPStatus.INTERNAL_SERVER_ERROR
    _error_text = 'GQL rendering failed'


class DBConnectingError(BaseError):
    """
    Database connection error handling
    """

    _status_code = http.HTTPStatus.INTERNAL_SERVER_ERROR
    _error_text = 'Database connection failed'


class ConflictStateError(BaseError):
    """
    Database conflict error handling
    """

    _status_code = http.HTTPStatus.CONFLICT
    _error_text = 'Operation has a conflict state'


class ProcessingError(BaseError):
    """
    internal server error handling
    """

    _status_code = http.HTTPStatus.INTERNAL_SERVER_ERROR
    _error_text = 'Something went wrong'


class RequestDataError(BaseError):
    """
    Bad request error handling
    """

    _status_code = http.HTTPStatus.BAD_REQUEST
    _error_text = 'Request parameters are incorrect'


class JsonBadRequest(BaseError):
    """
    Bad request error handling
    """

    _status_code = http.HTTPStatus.BAD_REQUEST
    _error_text = 'Request data is not valid'


class FailedServiceCallError(BaseError):
    """
    External service failed call error handling
    """

    _status_code = http.HTTPStatus.CONFLICT
    _error_text = 'Call to external API failed'
