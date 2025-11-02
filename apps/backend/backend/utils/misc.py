"""
backend.utils.misc
"""

import os
import re
from pathlib import Path
from random import SystemRandom
from typing import Any, Dict, Iterable, List, Optional, Union

from aiohttp import web
from stream_chat import StreamChatAsync
from tartiflette.execution.types import ResolveInfo
from tartiflette.language.ast import FieldNode

from backend.apps.account.types import UserRoleStates
from backend.apps.chat.types import ChatUserRole
from backend.apps.cms.extractors.protocols import (
    ExtractedCMSWebhookDataProtocol,
)
from backend.apps.cms.stores.cached_cms_story import CachedCMSStory
from backend.apps.cms.stores.published_cms_story import PublishedCMSStory
from backend.main import logger, settings
from backend.utils.graphql_request_context import GraphQLRequestContext


class Source:
    """
    GraphQL AST source representation. Snippet is taken from

    https://github.com/graphql-python/graphql-core/blob/
    fe703f0d176c78b205d2abf929193f1e910fe4a0/graphql/language/source.py#L4
    """

    __slots__ = 'body', 'name'

    def __init__(self, body: str, name: str = 'GraphQL') -> None:
        self.body = body
        self.name = name

    def __eq__(self, other):
        return self is other or (
            isinstance(other, Source)
            and self.body == other.body
            and self.name == other.name
        )


class Loc:
    """
    GraphQL AST location representation. Snippet is taken from

    https://github.com/graphql-python/graphql-core/blob/
    fe703f0d176c78b205d2abf929193f1e910fe4a0/graphql/language/parser.py#L91
    """

    __slots__ = 'start', 'end', 'source'

    def __init__(
        self, start: int, end: int, source: Optional[Union[Source, str]] = None
    ) -> None:
        self.start = start
        self.end = end
        self.source = source

    def __repr__(self) -> str:
        source = f' source={self.source}' if self.source else ''
        return f'<Loc start={self.start} end={self.end}{source}>'

    def __eq__(self, other):
        return (
            isinstance(other, Loc)
            and self.start == other.start
            and self.end == other.end
            and self.source == other.source
        )


class Node:
    """
    GraphQL AST node representation. Snippet is taken from

    https://github.com/graphql-python/graphql-core/blob/
    fe703f0d176c78b205d2abf929193f1e910fe4a0/graphql/language/ast.py#L10
    """

    __slots__ = ()
    _fields: Iterable[str] = ()
    loc: Optional[Loc] = None


def ast_to_dict(node: Union[Node, List[str], str], include_loc: bool = False):
    """
    Function for GraphQL Abstract Syntax Tree to python dict transformation.
    The snippet is taken from

    https://github.com/graphql-python/graphql-core/blob/
    fe703f0d176c78b205d2abf929193f1e910fe4a0/graphql/utils/ast_to_dict.py#L4

    to skip full package installing.
    """

    if isinstance(node, Node):
        d: Dict[str, Any] = {'kind': node.__class__.__name__}

        if hasattr(node, '_fields'):
            for field in node._fields:
                d[field] = ast_to_dict(getattr(node, field), include_loc)

        if include_loc and hasattr(node, 'loc') and node.loc:
            d['loc'] = {'start': node.loc.start, 'end': node.loc.end}

        return d

    elif isinstance(node, list):
        return [ast_to_dict(item, include_loc) for item in node]

    return node


def generate_code(length: int = 4) -> str:
    """
    Generate SMS code for phone verification process.
    """

    crypto_gen = SystemRandom()
    return ''.join(str(crypto_gen.randint(0, 9)) for _ in range(length))


def normalize_phone(phone: str) -> str:
    """
    Normalize phone number (remove `+` sign)
    """

    normalized = re.sub(r'\D+', '', str(phone) or '')
    if normalized and not normalized.startswith('+'):
        return f'+{normalized}'
    return normalized


def collect_fields(leaf: FieldNode) -> List[str]:
    """
    Recursively collect resolvers names from the GraphQL request
    """

    fields_set = []

    if leaf.selection_set:
        fields_set.append(leaf.name.value)
        for sub_leaf in leaf.selection_set.selections:
            if isinstance(sub_leaf, FieldNode) and sub_leaf.selection_set:
                fields_set.append(sub_leaf.name.value)
                collect_fields(sub_leaf)

    return fields_set


def get_fields(info: ResolveInfo) -> set:
    """
    Call collect_fields with ResolveInfo
    """

    result = []

    operation = ast_to_dict(info.operation)
    if operation.selection_set:
        for leaf in operation.selection_set.selections:
            resolvers = collect_fields(leaf)
            result.extend(resolvers)

    return set(result)


def get_graph_modules_docstrings() -> List[str]:
    """
    Get module-level docstrings of Python modules.
    The script is walking down from the project root, gets the relative paths of all the
    python modules located in the `resolvers`, `mutations` or `directives` packages and
    extracts the modules docstrings.
    """

    root_dir = Path(__file__).parents[1]
    docstrings_set = set()
    for dir_, _, files in os.walk(root_dir):
        for file_name in files:
            rel_dir = os.path.relpath(dir_, root_dir)
            rel_file = os.path.join(rel_dir, file_name)

            try:
                parent_dir = rel_dir.split('/')[-1]
            except IndexError:
                continue

            if parent_dir in (
                'resolvers',
                'mutations',
                'directives',
                'subscriptions',
            ) and not rel_file.endswith('__init__.py'):
                file_ = os.path.join(root_dir, rel_file)

                try:
                    co = compile(open(file_).read(), file_, 'exec')
                    if co.co_consts and isinstance(co.co_consts[0], str):
                        docstring = co.co_consts[0]
                        docstring = docstring.strip()
                        docstrings_set.add(docstring)
                except Exception:
                    logger.warning(
                        f'Failed to load Tartiflette module from {file_}'
                    )
    return list(docstrings_set)


async def sync_existing_accounts_with_chat_api(app: web.Application) -> None:
    """
    Sync existing database users with the chat API.
    """

    try:
        connections_pool = app['pool']

        async with connections_pool.acquire() as conn:
            # get all account records
            accounts = await conn.fetch(
                """
                select  a.*, i.image_url as avatar_image
                from    account a
                left join image i on i.entity_id = a.account_id and i.entity_type = 'ACCOUNT'::imageentitytypes;
                """
            )

        users = []
        for account in accounts:
            chat_role = ChatUserRole.CUSTOMER.value
            if account.get('account_state') == UserRoleStates.VENDOR.value:
                chat_role = ChatUserRole.HOST.value
            if account.get('is_admin'):
                chat_role = ChatUserRole.ADMIN.value

            account_chat_details = {
                'id': str(account.get('chat_user_id')),
                'account_id': str(account.get('account_id')),
                'name': ' '.join(
                    [account.get('first_name'), account.get('last_name')]
                ),
                'account_role': chat_role,
                'avatar_link': account.get('avatar_image', ''),
            }
            users.append(account_chat_details)

        async with StreamChatAsync(
            api_key=str(settings.STREAM_API_KEY),
            api_secret=str(settings.STREAM_API_SECRET),
        ) as chat_client:
            await chat_client.upsert_users(users)
    except Exception as exc:
        logger.warning('Accounts details synchronization with Chat API failed')
        logger.warning(exc)
    else:
        logger.info('Users chat details synchronized successfully')


async def get_cms_story(
    story_id: str, full_slug: str, app: web.Application
) -> None:
    """
    Get CMS story by ID and full slug
    """

    cms_story_component = PublishedCMSStory()
    extracted_cms_webhook_protocol = ExtractedCMSWebhookDataProtocol(
        cms_webhook_data={
            'story_id': story_id,
            'full_slug': full_slug,
        }
    )
    cms_story_component.input(extracted_cms_webhook_protocol)
    cms_story_protocol = await cms_story_component.output()
    context = GraphQLRequestContext()
    context.req = GraphQLRequestContext()
    context.req.app = app
    cached_cms_story_component = CachedCMSStory(request=context)
    cached_cms_story_component.input(extracted_cms_webhook_protocol)
    cached_cms_story_component.input(cms_story_protocol)
    await cached_cms_story_component.output()


async def warm_up_cache(app: web.Application) -> None:
    """
    Warm up Redis cache with the most frequently used data.
    """

    # Save CMS Home story to Redis
    await get_cms_story('50944489', 'home', app)

    # Save CMS Footer story to Redis
    await get_cms_story('84003413', 'blocks/footer', app)

    # Save CMS About Us story to Redis
    await get_cms_story('97163378', 'about-us', app)

    # Save CMS Home Vendor story to Redis
    await get_cms_story('51016470', 'vendor', app)

    logger.info(
        'Cache warmed up with the most frequently used data: Home and Footer stories from CMS'
    )
