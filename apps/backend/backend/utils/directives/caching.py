"""
backend.utils.directives.caching
"""

import json
from typing import Any, Dict, Callable, Optional, List, Tuple

from tartiflette import Directive, TartifletteError
from tartiflette.language.ast import DocumentNode
from tartiflette.schema.schema import GraphQLSchema

from backend.apps.base.mixins.cache_mixin import CacheMixin

# from backend.main import logger


QUERY_CACHE_SET = {
    'get_all_feedbacks',
    'get_all_locations',
    'get_collection',
    # 'get_collection_spaces',  # TODO: invalidate when collection spaces are updated
    # 'get_specific_seo_entity',  # TODO: Invalidate when spaces are updated
    'get_top_spaces',
    'get_all_faq_categories',
    'get_main_menu_data',
}

# Specific cache TTLs for specific queries (default TTL is 48 hours)
QUERY_TTL_MAP = {
    'get_all_locations': 86_400,  # 24 hours
    'get_main_menu_data': 604_800,  # 1 week
}


def can_be_cached(
    document: DocumentNode,
    operation_name: Optional[str],
    variables: Optional[Dict[str, Any]],
) -> Tuple[str, int]:
    """
    Check if the query can be cached.
    Returns cache key and TTL.
    """

    default_ttl = 172_800  # 48 hours

    try:
        query_name = (
            document.definitions[0].selection_set.selections[0].name.value
        )
    except Exception:
        return '', default_ttl

    if query_name not in QUERY_CACHE_SET:
        return '', default_ttl

    ttl = QUERY_TTL_MAP.get(query_name, default_ttl)

    if operation_name:
        query_name = f'{query_name}:{operation_name}'

    if variables is not None:
        if variables:
            cache_key = f'{query_name}:{json.dumps(variables)}'
        else:
            cache_key = query_name
    else:
        try:
            query_args = (
                document.definitions[0].selection_set.selections[0].arguments
            )
            query_args_values = {
                arg.name.value: arg.value.value for arg in query_args
            }
            if query_args_values:
                cache_key = f'{query_name}:{json.dumps(query_args_values)}'
            else:
                cache_key = query_name
        except Exception:
            cache_key = ''

    return cache_key, ttl


@Directive('cacheSchemaResponse')
class CachingDirective:
    """
    Directive to cache the query results.
    """

    async def on_schema_execution(
        self,
        directive_args: Dict[str, Any],
        next_directive: Callable,
        schema: GraphQLSchema,
        document: DocumentNode,
        parsing_errors: Optional[List[TartifletteError]],
        operation_name: Optional[str],
        context: Optional[Dict[str, Any]],
        variables: Optional[Dict[str, Any]],
        initial_value: Optional[Any],
    ):
        cache_key, ttl = can_be_cached(document, operation_name, variables)
        if (
            not cache_key
            or not context
            or not context.get('app', {}).get('redis')
        ):
            return await next_directive(
                schema,
                document,
                parsing_errors,
                operation_name,
                context,
                variables,
                initial_value,
            )

        caching_mixin = CacheMixin()
        cached_result = await caching_mixin.get_cached_result(
            cache=context['app']['redis'], key=cache_key
        )
        if cached_result:
            return cached_result

        results = await next_directive(
            schema,
            document,
            parsing_errors,
            operation_name,
            context,
            variables,
            initial_value,
        )
        next_directive_errors = results.get('errors')
        if next_directive_errors:
            return results

        await caching_mixin.cache_result(
            cache=context['app']['redis'],
            key=cache_key,
            target=results,
            ttl=ttl,
        )

        return results
