"""
backend.utils.directives.role
"""

from typing import Any, Dict, Callable, Optional, Union

from asyncpg.pool import PoolConnectionProxy
from buildpg import funcs, V, Values
from buildpg.clauses import Where
from tartiflette import Directive
from tartiflette.language.ast import (
    FieldNode,
    DirectiveNode,
    ArgumentNode,
    InputValueDefinitionNode,
)

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.utils import exceptions


@Directive('owner')
class OwnerPermissionDirective(SQLReadingMixin):
    """
    Directive to limit access to user who is not the owner of the entity
    """

    SQL_FILE_PATH: str = ''

    _sql_resolution_map = {
        'space_id': '_has_access_to_space',
        'spaces_ids': '_has_access_to_spaces',
        'venue_id': '_has_access_to_venue',
        'organisation_id': '_has_access_to_organisation',
        'collection_id': '_has_access_to_collection',
        'booking_id': '_has_access_to_booking',
        'invoice_id': '_has_access_to_invoice',
    }

    async def on_argument_execution(
        self,
        directive_args: Dict[str, Any],
        next_directive: Callable,
        parent_node: Union[FieldNode, DirectiveNode],
        argument_definition_node: InputValueDefinitionNode,
        argument_node: Optional[ArgumentNode],
        value: Any,
        ctx: Optional[Dict[str, Any]],
    ) -> Any:
        """
        Restrict the access to the query/mutation if the user is not the owner of the object.
        The object (organization, venue, space) if being defined from the `argument_node` recursively.
        """

        pool_ = ctx['app']['pool'] if ctx else None
        account = ctx['req'].get('account') if ctx else None
        account_id = account.account_id if account else None
        organisation_id = account.organisation_id if account else None
        account_state = account.account_state if account else None
        input_args = value

        if argument_node and argument_node.name.value != 'input':
            try:
                v = argument_node.value.value

                # input value is always a string
                # for the invoice case the ID must remain a string
                if v.isnumeric():
                    entity_id = int(argument_node.value.value)
                else:
                    entity_id = argument_node.value.value
            except AttributeError:
                entity_id = value
            input_args = {argument_node.name.value: entity_id}

        if not account:
            raise exceptions.ApiPermissionError(
                entity=self.__class__.__name__,
                error_text='You must be logged in',
            )

        async with pool_.acquire() as conn:
            is_allowed = False
            for k, v in self._sql_resolution_map.items():
                entity_id = input_args.get(k)

                if entity_id is not None:
                    is_allowed = await getattr(self, v)(
                        conn,
                        entity_id=entity_id,
                        account_id=account_id,
                        organisation_id=organisation_id,
                        account_state=account_state,
                    )

        if not is_allowed:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_meta={
                    'input_args': input_args,
                    'account_id': account_id,
                    'organisation_id': organisation_id,
                    'account_state': account_state,
                },
                error_text='User has no access to the resource',
            )

        return await next_directive(
            parent_node, argument_definition_node, argument_node, value, ctx
        )

    async def _has_access_to_collection(
        self,
        conn: PoolConnectionProxy,
        **kwargs: Dict[str, Any],
    ) -> bool:
        """
        Check if the user has access to the organisation collection.
        Must be one of:
        - vendor of one of the collection organisations
        - team member of one of the collection organisations
        """

        self.SQL_FILE_PATH = (
            'apps/collection/queries/has_access_to_collection.sql'
        )
        account_id = kwargs.get('account_id')
        collection_id = kwargs.get('entity_id')
        organisation_id = kwargs.get('organisation_id')
        return bool(
            await conn.fetchval_b(
                self._query,
                account_id=funcs.cast(account_id, 'int'),
                collection_id=funcs.cast(collection_id, 'int'),
                organisation_id=funcs.cast(organisation_id, 'int'),
            )
        )

    async def _has_access_to_organisation(
        self,
        conn: PoolConnectionProxy,
        **kwargs: Dict[str, Any],
    ) -> bool:
        """
        Check if the user has access to the organisation.
        Must be one of:
        - vendor
        - team member
        """

        self.SQL_FILE_PATH = (
            'apps/organisation/queries/has_access_to_organisation.sql'
        )
        account_id = kwargs.get('account_id')
        organisation_id = kwargs.get('entity_id')
        return bool(
            await conn.fetchval_b(
                self._query,
                account_id=funcs.cast(account_id, 'int'),
                organisation_id=funcs.cast(organisation_id, 'int'),
            )
        )

    async def _has_access_to_venue(
        self,
        conn: PoolConnectionProxy,
        **kwargs: Dict[str, Any],
    ) -> bool:
        """
        Check if the user has access to the venue.
        Must be one of:
        - vendor
        - team member
        """

        self.SQL_FILE_PATH = 'apps/venue/queries/has_access_to_venue.sql'
        account_id = kwargs.get('account_id')
        venue_id = kwargs.get('entity_id')
        return bool(
            await conn.fetchval_b(
                self._query,
                account_id=funcs.cast(account_id, 'int'),
                venue_id=funcs.cast(venue_id, 'int'),
            )
        )

    async def _has_access_to_space(
        self,
        conn: PoolConnectionProxy,
        **kwargs: Dict[str, Any],
    ) -> bool:
        """
        Check if the user has access to the space.
        Must be one of:
        - vendor
        - team member
        """

        self.SQL_FILE_PATH = 'apps/space/queries/has_access_to_space.sql'
        account_id = kwargs.get('account_id')
        space_id = kwargs.get('entity_id')
        where = Where(V('s.space_id') == space_id)
        return bool(
            await conn.fetchval_b(
                self._query,
                account_id=funcs.cast(account_id, 'int'),
                where=where,
            )
        )

    async def _has_access_to_spaces(
        self,
        conn: PoolConnectionProxy,
        **kwargs: Dict[str, Any],
    ) -> bool:
        """
        Check if the user has access to the spaces with provided IDs.
        Must be one of:
        - vendor
        - team member
        """

        self.SQL_FILE_PATH = 'apps/space/queries/has_access_to_space.sql'
        account_id = kwargs.get('account_id')
        space_ids = kwargs.get('entity_id', [0])
        where = Where(V('s.space_id').in_(Values(*space_ids)))
        result = await conn.fetch_b(
            self._query, account_id=funcs.cast(account_id, 'int'), where=where
        )
        return len(result) == len(space_ids)

    async def _has_access_to_booking(
        self,
        conn: PoolConnectionProxy,
        **kwargs: Dict[str, Any],
    ) -> bool:
        """
        Check if the user has access to the booking.
        User must be one of:
        - vendor of the booked space
        - team member of the space organisation
        - booker
        - booking payer
        """

        self.SQL_FILE_PATH = 'apps/booking/queries/has_access_to_booking.sql'
        account_id = kwargs.get('account_id')
        booking_id = kwargs.get('entity_id')
        account_state = kwargs.get('account_state')
        return bool(
            await conn.fetchval_b(
                self._query,
                account_id=funcs.cast(account_id, 'int'),
                booking_id=funcs.cast(booking_id, 'int'),
                account_state=funcs.cast(account_state, 'accountstates'),
            )
        )

    async def _has_access_to_invoice(
        self,
        conn: PoolConnectionProxy,
        **kwargs: Dict[str, Any],
    ) -> bool:
        """
        Check if the user has access to the invoice (INVOICE, REFUND, PAYOUT).
        User must be one of BOOKER/PAYER to get access to the INVOICE/REFUND documents
        or one of OWNER/TEAM_MEMBER to get access to the PAYOUT documents.
        """

        self.SQL_FILE_PATH = 'apps/invoice/queries/has_access_to_invoice.sql'
        account_id = kwargs.get('account_id')
        invoice_id = kwargs.get('entity_id')
        return bool(
            await conn.fetchval_b(
                self._query,
                account_id=funcs.cast(account_id, 'int'),
                invoice_id=funcs.cast(invoice_id, 'varchar'),
            )
        )
