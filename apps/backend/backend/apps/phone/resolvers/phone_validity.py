"""
backend.apps.phone.resolvers.phone_validity
"""

from typing import Any, Dict, Optional

from pydantic import ValidationError
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.phone.models import PhoneInput
from backend.utils import exceptions
from backend.utils.graphql_request_context import GraphQLRequestContext


@Resolver('Query.phone_validity')
@ChainWrapper
async def phone_validity(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Check phone validity.
    """

    intro = kwargs['intro']
    request = intro.request

    try:
        result = PhoneInput(phone=request.get('input'))
        is_valid = bool(result.phone)
        response_data = {'is_valid': is_valid}
    except ValidationError as exc:
        raise exceptions.JsonBadRequest(
            error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
            entity='phone',
            error_key='phone.validation',
            error_meta={'request': request},
        ) from exc
    except Exception as exc:
        raise exceptions.JsonBadRequest(
            error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
            entity='phone',
            error_key='phone.error_input',
            error_meta={'request': request},
        ) from exc
    return response_data
