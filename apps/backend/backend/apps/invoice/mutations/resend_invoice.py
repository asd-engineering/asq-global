"""
backend.apps.invoice.mutations.resend_invoice
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.invoice.extractors.extracted_invoice_id import (
    ExtractedInvoiceId,
)
from backend.apps.invoice.signals.sent import InvoiceSent
from backend.apps.invoice.stores.resent_document import ResentDocument
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _invoice_resending_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_invoice_id': ExtractedInvoiceId(),
                'resent': InvoiceSent(),
                'resent_document': ResentDocument(request=request),
            }
        )
        .with_relations(
            {
                'resent': {
                    'resent_document': [
                        'db_connected',
                        'extracted_invoice_id',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.resend_invoice')
@ChainWrapper
async def resend_invoice(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of resending the invoice to the user
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _invoice_resending_flow(conn, ctx).resolved(intro)
    return outro.response
