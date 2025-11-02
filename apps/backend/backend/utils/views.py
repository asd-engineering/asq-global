"""
backend.utils.views
"""

from typing import Any, Callable, Iterable

from aiohttp import web

from backend.utils.exceptions import error_response


__all__ = ('action', 'BaseViewSet')


def action(path: str, method: str, **kwargs: Any) -> Callable:
    """
    Decorator for class-based views
    """

    def decorator(func):
        func.path = path
        func.method = method
        func.initkwargs = kwargs
        return func

    return decorator


class BaseViewSet:
    prefix_api_path = ''
    permissions = ()

    @classmethod
    def as_view(cls, handler):
        async def view(request):
            self = cls()
            self.path = handler.path
            self.method = handler.method
            self.request = request
            for k, v in handler.initkwargs.items():
                setattr(self, k, v)
            return await self.dispatch(
                getattr(self, handler.__name__), request
            )

        view.__doc__ = handler.__doc__
        return view

    async def dispatch(self, handler, request):
        try:
            await self.check_permissions(handler, request)
            return await handler(request)
        except Exception as exc:
            return await error_response(exc)

    async def check_permissions(
        self, handler: Any, request: web.Request
    ) -> None:
        permissions = self.permissions

        if permissions and not isinstance(permissions, Iterable):
            permissions = (permissions,)

        for perm in permissions:  # type: ignore
            perm_response = await perm().has_permission(request, handler)  # type: ignore
            if not perm_response.is_allowed:
                raise perm_response.error(
                    error_type=perm_response.error_type,
                    entity=perm_response.error_entity,
                    error_key=perm_response.error_key,
                    error_text=perm_response.error_text,
                )
