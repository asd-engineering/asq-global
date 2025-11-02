"""
backend.utils.permissions
"""

import operator
from typing import Callable, Type, Optional

from aiohttp.web_request import Request
from pydantic.dataclasses import dataclass

from backend.apps.account.models import AccountModel
from backend.apps.account.types import UserRoleStates
from backend.apps.base.config import ArbitraryValidationConfig
from backend.utils import exceptions


@dataclass(config=ArbitraryValidationConfig)
class PermissionResponse:
    """
    Pydantic dataclass with permission meta information
    """

    is_allowed: bool
    error_entity: str
    error: Optional[Type[exceptions.BaseError]] = None
    error_type: Optional[exceptions.ErrorTypes] = exceptions.ErrorTypes.GENERAL
    error_key: Optional[str] = None
    error_text: Optional[str] = None
    reverse_error_text: Optional[str] = None  # for cases with Not(Perm)


class BasePermission:
    """
    Base class for permissions
    """

    async def has_permission(
        self, request: Request, view: Callable
    ) -> PermissionResponse:
        """
        Check the access permission.
        Return PermissionResponse instance
        """
        raise NotImplementedError


class AllowAny(BasePermission):
    """
    Any user has an access permission to the resource.
    """

    async def has_permission(
        self, request: Request, view: Callable
    ) -> PermissionResponse:
        """
        Access is always allowed
        """
        return PermissionResponse(is_allowed=True, error_entity='access')


class IsAuthenticated(BasePermission):
    """
    Only authenticated users have access permission to the resource.
    """

    async def has_permission(
        self, request: Request, view: Callable
    ) -> PermissionResponse:
        """
        Check the access permission.
        """
        account = request.get('account')

        return PermissionResponse(
            is_allowed=bool(account),
            error=exceptions.ApiPermissionError,
            error_entity='access',
            error_text='You must be logged in',
        )


class IsVendor(BasePermission):
    """
    Only vendors have access permission to the resource.
    """

    async def has_permission(
        self, request: Request, view: Callable
    ) -> PermissionResponse:
        """
        Check the access permission.
        """
        account = request.get('account')

        is_vendor = (
            account.account_state == UserRoleStates.VENDOR
            if account
            else False
        )

        return PermissionResponse(
            is_allowed=is_vendor,
            error=exceptions.ApiAccessError,
            error_entity='access',
            error_text='You must be a vendor',
        )


class IsCollectionOwner(BasePermission):
    """
    Access is allowed only for the organisation vendor.
    """

    async def has_permission(
        self, request: Request, view: Callable
    ) -> PermissionResponse:
        """
        Check the access permission.
        """

        is_allowed = False
        account = request.get('account')
        account_id = account.account_id if account else 0

        try:
            _json = await request.json()
            collection_id = _json['collection_id']
        except Exception:
            collection_id = request.match_info.get('collection_id')

        if collection_id:
            if collection_id in (0, '0'):
                is_allowed = True
            else:
                async with request.app['pool'].acquire() as conn:
                    is_allowed = await conn.fetchval_b(
                        """
                        select  true
                        from    account a
                        join	account_organisation_role aor on a.account_id = aor.account_id
                        join    "role" r on aor.role_id = r.role_id
                        join	organisation o on aor.organisation_id = o.organisation_id
                        join    rel_organisation_collection roc on o.organisation_id = roc.organisation_id
                        join    collection c on roc.collection_id = c.collection_id
                        where	c.collection_id = :collection_id::int
                        and     a.account_id = :account_id::int
                        and     r.role_type = 'OWNER'::roletype;
                        """,
                        account_id=account_id,
                        collection_id=int(collection_id),
                    )

        return PermissionResponse(
            is_allowed=bool(is_allowed),
            error=exceptions.NotFoundError,
            error_entity=self.__class__.__name__,
            error_text='You must be an owner of one of the collection organisations to access the resource',
        )


class IsVenueOwner(BasePermission):
    """
    Access is allowed only for the organisation members.
    """

    async def has_permission(
        self, request: Request, view: Callable
    ) -> PermissionResponse:
        """
        Check the access permission.
        """

        is_allowed = True
        account = request.get('account')
        account_id = account.account_id if account else 0

        try:
            _json = await request.json()
            venue_id = _json['venue_id']
        except Exception:
            venue_id = request.match_info.get('venue_id')

        if venue_id:
            async with request.app['pool'].acquire() as conn:
                is_allowed = await conn.fetchval_b(
                    """
                    select  true
                    from    account a
                    join	account_organisation_role aor on a.account_id = aor.account_id
                    join	organisation o on aor.organisation_id = o.organisation_id
                    join    venue v on o.organisation_id = v.organisation_id
                    where	v.venue_id = :venue_id::int
                    and     a.account_id = :account_id::int;
                    """,
                    account_id=account_id,
                    venue_id=int(venue_id),
                )

        return PermissionResponse(
            is_allowed=bool(is_allowed),
            error=exceptions.NotFoundError,
            error_entity='venue',
            error_text='You must be an owner to see venue details',
        )


class IsSpaceOwner(BasePermission):
    """
    Access is allowed only for the organisation members.
    """

    async def has_permission(
        self, request: Request, view: Callable
    ) -> PermissionResponse:
        """
        Check the access permission.
        """

        is_allowed = True
        account = request.get('account')
        account_id = account.account_id if account else 0

        try:
            _json = await request.json()
            space_id = _json['space_id']
        except Exception:
            space_id = request.match_info.get('space_id')

        if space_id:
            async with request.app['pool'].acquire() as conn:
                is_allowed = await conn.fetchval_b(
                    """
                    select  true
                    from    account a
                    join	account_organisation_role aor on a.account_id = aor.account_id
                    join	organisation o on aor.organisation_id = o.organisation_id
                    join    venue v on o.organisation_id = v.organisation_id
                    join    "space" s on v.venue_id = s.venue_id
                    where	s.space_id = :space_id::int
                    and     a.account_id = :account_id::int;
                    """,
                    account_id=account_id,
                    space_id=int(space_id),
                )

        return PermissionResponse(
            is_allowed=bool(is_allowed),
            error=exceptions.NotFoundError,
            error_entity='space',
            error_text='You must be an owner to see space details',
        )


class CanDeleteAvatar(BasePermission):
    """
    Users can delete only his/her own avatar image.
    """

    async def has_permission(
        self, request: Request, view: Callable
    ) -> PermissionResponse:
        """
        Check the access permission.
        """

        account: Optional[AccountModel] = request.get('account') or None
        request_account_id: str = request.match_info.get(
            'account_id', ''
        )  # always str

        can_delete: bool = (
            request_account_id.isdigit()
            and account is not None
            and account.account_id == int(request_account_id)
        )
        return PermissionResponse(
            is_allowed=can_delete,
            error=exceptions.ApiAccessError,
            error_entity='access',
            error_text='You can delete only your own avatar image',
        )


class HideVenueWhenUnpublished(BasePermission):
    """
    When the venue is unpublished only vendor can have an access to it.
    """

    async def has_permission(
        self, request: Request, view: Callable
    ) -> PermissionResponse:
        """
        Check the access permission.
        """
        account = request.get('account')

        account_id = account.account_id if account else 0
        venue_id = request.match_info.get('venue_id') or 0

        async with request.app['pool'].acquire() as conn:
            is_allowed = await conn.fetchval_b(
                """
                select  case when v.is_active is true then true
                        when aor.account_id = :account_id::int then true
                        else false
                        end is_allowed
                from    venue v
                join	organisation o on v.organisation_id = o.organisation_id
                left join account_organisation_role aor
                on aor.organisation_id = o.organisation_id
                and aor.account_id = :account_id::int
                where	v.venue_id = :venue_id::int;
                """,
                account_id=account_id,
                venue_id=int(venue_id),
            )

        return PermissionResponse(
            is_allowed=bool(is_allowed),
            error=exceptions.NotFoundError,
            error_entity='venue',
            error_text='You must be an owner to see unpublished venues',
        )


class HideSpaceWhenUnpublished(BasePermission):
    """
    When the space is unpublished only vendor can have an access to it.
    """

    async def has_permission(
        self, request: Request, view: Callable
    ) -> PermissionResponse:
        """
        Check the access permission.
        """

        account = request.get('account')

        account_id = account.account_id if account else 0
        space_id = request.match_info.get('space_id') or 0

        async with request.app['pool'].acquire() as conn:
            is_allowed = await conn.fetchval_b(
                """
                select  case when s.is_active is true then true
                        when aor.account_id = :account_id::int then true
                        else false
                        end is_allowed
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join	organisation o on v.organisation_id = o.organisation_id
                left join account_organisation_role aor
                on aor.organisation_id = o.organisation_id
                and aor.account_id = :account_id::int
                where	s.space_id = :space_id::int;
                """,
                account_id=account_id,
                space_id=int(space_id),
            )

        return PermissionResponse(
            is_allowed=bool(is_allowed),
            error=exceptions.NotFoundError,
            error_entity='space',
            error_text='You must be an owner to see unpublished spaces',
        )


class IsInstanceHiddenWhenUnpublished(BasePermission):
    """
    When the space or venue is unpublished only vendor can have an access to it (for slugs).
    """

    async def has_permission(
        self, request: Request, view: Callable
    ) -> PermissionResponse:
        """
        Check the access permission.
        """
        account = request.get('account')

        account_id = account.account_id if account else 0
        req_body = await request.json()
        slug = req_body.get('slug')

        async with request.app['pool'].acquire() as conn:
            result = await conn.fetchrow_b(
                """
                select  case when s.is_active is true then true
                        when aor.account_id = :account_id::int then true
                        else false
                        end is_allowed
                ,       'space' as entity
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join	organisation o on v.organisation_id = o.organisation_id
                left join account_organisation_role aor
                on 		aor.organisation_id = o.organisation_id
                and 	aor.account_id = :account_id::int
                where	s.space_url = :slug::text
                union
                select  case when v.is_active is true then true
                        when aor.account_id = :account_id::int then true
                        else false
                        end is_allowed
                ,       'venue' as entity
                from    venue v
                join	organisation o on v.organisation_id = o.organisation_id
                left join account_organisation_role aor
                on 		aor.organisation_id = o.organisation_id
                and 	aor.account_id = :account_id::int
                where	v.venue_url = :slug::text;
                """,
                account_id=account_id,
                slug=slug,
            )

        entity = result.get('entity') if result else 'slug'
        is_allowed = result.get('is_allowed') if result else True

        return PermissionResponse(
            is_allowed=bool(is_allowed),
            error=exceptions.NotFoundError,
            error_entity=entity,
            error_text=f'You must be an owner to see unpublished {entity}s',
        )


class Condition:
    """
    Provides a simple way to define complex and multi-depth
    (with logic operators) permissions tree.

    Example of usage:
    #>>> Or(Perm1, Perm2)

    #>>> And(Perm3, Not(Perm4))

    #>>> Or(And(perm1, perm2), And(perm3, perm4))
    """

    def __init__(self, *perms_or_conds, operator_=operator.and_) -> None:
        """
        Class init
        """
        self.perms_or_conds = perms_or_conds
        self.operator_ = operator_

    def __repr__(self) -> str:
        """
        Class instance representation string
        """
        return f'{self.operator_}: {self.perms_or_conds}'

    def __call__(self, *args, **kwargs):
        return self

    @classmethod
    def And(cls, *perms_or_conds) -> 'Condition':
        return cls(*perms_or_conds)

    @classmethod
    def Or(cls, *perms_or_conds):
        return cls(*perms_or_conds, operator_=operator.or_)

    @classmethod
    def Not(cls, *perms_or_conds) -> 'Condition':
        return cls(*perms_or_conds, operator_=operator.not_)

    async def has_permission(
        self, request: Request, view: Callable
    ) -> PermissionResponse:
        """
        Check the access permission.
        """
        return await self._check_permission(request, view)

    async def _check_permission(
        self, request: Request, view: Callable
    ) -> PermissionResponse:
        total_result = None

        for cond in self.perms_or_conds:
            # for complex permissions checking Or(And(perm1, perm2), And(perm3, perm4))
            if isinstance(cond, Condition):
                perm_response = await cond._check_permission(request, view)
            else:
                perm_response = await cond().has_permission(request, view)

            if total_result is None:
                error = perm_response.error
                error_type = perm_response.error_type
                error_entity = perm_response.error_entity

                if self.operator_ == operator.not_:
                    is_allowed = self.operator_(perm_response.is_allowed)
                    error_message = perm_response.reverse_error_text
                else:
                    is_allowed = perm_response.is_allowed
                    error_message = perm_response.error_text

                total_result = PermissionResponse(
                    is_allowed=is_allowed,
                    error=error,
                    error_type=error_type,
                    error_entity=error_entity,
                    error_text=error_message,
                )

                # do not continue permissions check if at least one failed (except OR condition)
                if not is_allowed and self.operator_ != operator.or_:
                    break
            else:
                total_result = PermissionResponse(
                    is_allowed=self.operator_(
                        total_result.is_allowed, perm_response.is_allowed
                    ),
                    error=perm_response.error
                    if total_result.is_allowed
                    else total_result.error,
                    error_type=perm_response.error_type
                    if total_result.is_allowed
                    else total_result.error_type,
                    error_entity=total_result.error_entity,
                    error_text=perm_response.error_text
                    if total_result.is_allowed
                    else total_result.error_text,
                )

        return total_result  # type: ignore


C, Or, And, Not = Condition, Condition.Or, Condition.And, Condition.Not
