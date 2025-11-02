"""
backend.apps.organisation_bank.resolvers.specific_organisation_bank_info
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.organisation_bank.extractors.extracted_organisation_bank_fields import (
    ExtractedOrganisationBankFields,
)
from backend.apps.organisation_bank.signals.checked_bank_data import (
    CheckedBankData,
)
from backend.apps.organisation_bank.stores.specific_organisation_bank_data import (
    SpecificOrganisationBankData,
)
from backend.apps.organisation_bank.validators.validated_organisation_bank_fields import (
    ValidatedOrganisationBankFields,
)
from backend.apps.organisation_bank.validators.validated_previous_request import (
    ValidatedPreviousRequest,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def specific_organisation_bank_info_flow(
    connection: PoolConnectionProxy,
    request: GraphQLRequestContext,
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'checked': CheckedBankData(),
                'db_connected': DBConnector(connection),
                'extracted_bank_fields': ExtractedOrganisationBankFields(),
                'specific_bank_data': SpecificOrganisationBankData(
                    request=request
                ),
                'valid_bank_fields': ValidatedOrganisationBankFields(
                    request=request
                ),
                'valid_previous_bluem_request': ValidatedPreviousRequest(
                    request=request
                ),
            }
        )
        .with_relations(
            {
                'checked': {
                    'specific_bank_data': [
                        'db_connected',
                        {
                            'valid_bank_fields': [
                                'db_connected',
                                'extracted_bank_fields',
                            ]
                        },
                        {
                            'valid_previous_bluem_request': [
                                'db_connected',
                                'extracted_bank_fields',
                            ]
                        },
                    ]
                }
            }
        )
    )


@Resolver('Mutation.specific_organisation_bank_info')
@ChainWrapper(read_only=True)
async def specific_organisation_bank_info(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation to validate bank info
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await specific_organisation_bank_info_flow(conn, ctx).resolved(
        intro
    )
    return outro.response
