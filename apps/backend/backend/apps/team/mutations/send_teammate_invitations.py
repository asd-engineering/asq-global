"""
backend.apps.team.mutations.send_teammate_invitations
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.chat.stores.created_chat_tokens import CreatedChatTokens
from backend.apps.chat.stores.updated_chat_participants import (
    UpdatedChatParticipants,
)
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.role.stores.owner_role import VenueManagerRole
from backend.apps.team.extractors.extracted_emails import ExtractedEmails
from backend.apps.team.signals.listed import Listed
from backend.apps.team.stores.created_team_member_accounts import (
    CreatedTeamMemberAccounts,
)
from backend.apps.team.stores.created_venue_managers import (
    CreatedVenueManagers,
)
from backend.apps.team.stores.invited_accounts import InvitedAccounts
from backend.apps.team.stores.sent_invitation import SentInvitation
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def send_teammate_invitations_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'created_chat_tokens': CreatedChatTokens(),
                'created_team_member_accounts': CreatedTeamMemberAccounts(),
                'created_venue_managers': CreatedVenueManagers(
                    request=request
                ),
                'db_connected': DBConnector(connection),
                'extracted_emails': ExtractedEmails(),
                'invited_accounts': InvitedAccounts(),
                'listed': Listed(),
                'role': VenueManagerRole(),
                'sent_invitation': SentInvitation(request=request),
                'updated_chat_participants': UpdatedChatParticipants(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'sent_invitation': [
                        {
                            'created_venue_managers': [
                                'db_connected',
                                {
                                    'created_team_member_accounts': [
                                        'db_connected',
                                        {
                                            'invited_accounts': [
                                                'db_connected',
                                                'extracted_emails',
                                            ]
                                        },
                                    ],
                                    'role': 'db_connected',
                                    'created_chat_tokens': [
                                        'created_team_member_accounts',
                                        'db_connected',
                                    ],
                                },
                            ]
                        },
                    ],
                    'updated_chat_participants': [
                        'db_connected',
                        'sent_invitation',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.send_teammate_invitations')
@ChainWrapper()
async def send_teammate_invitations(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation for sending invitation links and return team members
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await send_teammate_invitations_flow(
        connection=conn, request=ctx
    ).resolved(intro)
    return outro.response
