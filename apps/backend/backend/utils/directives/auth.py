"""
backend.utils.directives.auth
"""

from typing import Any, Dict, Callable, Optional

from tartiflette import Directive
from tartiflette.execution.types import ResolveInfo

from backend.apps.role.role_type import RoleType
from backend.utils import exceptions


@Directive('auth')
class AuthPermissionDirective:
    """
    Directive to limit access if the user is not logged in.
    """

    @staticmethod
    async def on_field_execution(
        directive_args: Dict[str, Any],
        next_resolver: Callable,
        parent: Optional[Any],
        args: Dict[str, Any],
        ctx: Dict[str, Any],
        info: ResolveInfo,
    ) -> Any:
        """
        Blocks the field access if the user is not logged in.
        """

        if not ctx['req']['account']:
            raise exceptions.ApiPermissionError(entity='access')
        return await next_resolver(parent, args, ctx, info)


@Directive('admin')
class AdminPermissionDirective:
    """
    Directive to limit access if the user is not an admin.
    """

    @staticmethod
    async def on_field_execution(
        directive_args: Dict[str, Any],
        next_resolver: Callable,
        parent: Optional[Any],
        args: Dict[str, Any],
        ctx: Dict[str, Any],
        info: ResolveInfo,
    ) -> Any:
        """
        Blocks the query access if the user is not an admin.
        """

        account = ctx['req'].get('account')
        if not account:
            raise exceptions.ApiPermissionError(entity='access')

        if account.is_admin:
            return await next_resolver(parent, args, ctx, info)
        raise exceptions.ApiAccessError(
            entity='access',
            error_text='You must be an admin',
            error_meta={'account': account.model_dump()},
        )


@Directive('vendor')
class VendorPermissionDirective:
    """
    Directive to limit access if the user is not a vendor.
    """

    @staticmethod
    async def on_field_execution(
        directive_args: Dict[str, Any],
        next_resolver: Callable,
        parent: Optional[Any],
        args: Dict[str, Any],
        ctx: Dict[str, Any],
        info: ResolveInfo,
    ) -> Any:
        """
        Blocks the query access if the user is not a vendor.
        """

        account = ctx['req'].get('account')
        if not account:
            raise exceptions.ApiPermissionError(entity='access')

        if account.role_type in (RoleType.OWNER, RoleType.OWNER.value):
            return await next_resolver(parent, args, ctx, info)
        raise exceptions.ApiAccessError(
            entity='access',
            error_text='You must be an organisation owner',
            error_meta={'account': account.model_dump()},
        )


@Directive('show_if_auth')
class ShowIfAuthDirective:
    """
    Directive to limit response fields if the user is not logged in.
    """

    @staticmethod
    async def on_field_execution(
        directive_args: Dict[str, Any],
        next_resolver: Callable,
        parent: Optional[Any],
        args: Dict[str, Any],
        ctx: Dict[str, Any],
        info: ResolveInfo,
    ) -> Any:
        """
        Blocks the field resolving if the user is not logged in returning `null` instead the value.
        """

        if ctx['req']['account']:
            return await next_resolver(parent, args, ctx, info)
        return None
