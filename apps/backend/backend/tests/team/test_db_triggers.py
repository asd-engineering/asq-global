"""
backend.tests.team.test_db_triggers
"""

import pytest

from backend.apps.event.types import EventNames, EventStatuses, EventTypes
from backend.tests.conftest import truncate_table


@pytest.mark.asyncio
class TestTeamMemberInvitationEventPerformedTrigger:
    @staticmethod
    async def _get_organisation_id(conn):
        return await conn.fetchval(
            """
            select  o.organisation_id
            from    organisation o
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            order by random()
            limit   1;
            """
        )

    @staticmethod
    async def _add_team_member(conn, organisation_id, test_case=None):
        if test_case != 'user_is_a_vendor':
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                order by random()
                limit   1;
                """
            )
        else:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                where   aor.role_id = 1
                and     aor.organisation_id = $1
                order by random()
                limit   1;
                """,
                organisation_id,
            )
        assert account

        if test_case not in ('user_is_not_a_team_member', 'user_is_a_vendor'):
            await conn.execute(
                """
                insert into account_organisation_role(account_id, organisation_id, role_id)
                select $1, $2, 2;
                """,
                account['account_id'],
                organisation_id,
            )

        return account

    @pytest.mark.parametrize(
        'test_case',
        [
            'team_member_filled_first_and_last_names',  # action must be performed
            'team_member_filled_only_first_name',  # action must be performed
            'team_member_filled_only_last_name',  # action must be performed
            'team_member_no_name_updates',  # action must be active
            'user_is_not_a_team_member',  # no action
            'user_is_a_vendor',  # no action
        ],
    )
    async def test_team_member_invitation_event_performed(
        self, db_protocol_rollback, test_case
    ):
        conn = db_protocol_rollback.connection

        # clean `event_notification` table
        await truncate_table(conn, 'event_notification')

        organisation_id = await self._get_organisation_id(conn)
        # add team member to the organisation
        account = await self._add_team_member(conn, organisation_id, test_case)

        event_notifications = await conn.fetch(
            """
            select * from event_notification;
            """
        )

        if test_case not in ('user_is_not_a_team_member', 'user_is_a_vendor'):
            assert event_notifications
            assert (
                event_notifications[0]['event_name']
                == EventNames.TEAM_MEMBER_INVITED.value
            )
            assert (
                event_notifications[0]['event_type'] == EventTypes.ACTION.value
            )
            assert (
                event_notifications[0]['event_status']
                == EventStatuses.ACTIVE.value
            )
        else:
            assert not event_notifications

        # update account details
        if test_case in (
            'team_member_filled_first_and_last_names',
            'user_is_a_vendor',
            'user_is_not_a_team_member',
        ):
            await conn.execute(
                """
                update  account a
                set     first_name = 'New first name'
                ,       last_name = 'New last name'
                where   a.account_id = $1;
                """,
                account['account_id'],
            )
        elif test_case == 'team_member_filled_only_first_name':
            await conn.execute(
                """
                update  account a
                set     first_name = 'New first name'
                where   a.account_id = $1;
                """,
                account['account_id'],
            )
        elif test_case == 'team_member_filled_only_last_name':
            await conn.execute(
                """
                update  account a
                set     last_name = 'New last name'
                where   a.account_id = $1;
                """,
                account['account_id'],
            )
        elif test_case == 'team_member_no_name_updates':
            await conn.execute(
                """
                update  account a
                set     ts_updated = now()
                where   a.account_id = $1;
                """,
                account['account_id'],
            )

        # check the notification status
        event_notifications = await conn.fetch(
            """
            select * from event_notification;
            """
        )

        if test_case in (
            'team_member_filled_first_and_last_names',
            'team_member_filled_only_first_name',
            'team_member_filled_only_last_name',
        ):
            assert event_notifications
            assert (
                event_notifications[0]['event_name']
                == EventNames.TEAM_MEMBER_INVITED.value
            )
            assert (
                event_notifications[0]['event_type'] == EventTypes.ACTION.value
            )
            assert (
                event_notifications[0]['event_status']
                == EventStatuses.PERFORMED.value
            )
            assert event_notifications[0]['is_deleted']
        elif test_case in ('user_is_not_a_team_member', 'user_is_a_vendor'):
            assert not event_notifications
        else:
            assert (
                event_notifications[0]['event_status']
                == EventStatuses.ACTIVE.value
            )
            assert not event_notifications[0]['is_deleted']


@pytest.mark.asyncio
class TestTeamMemberInvitationEventTrigger:
    @staticmethod
    async def _get_organisation_id(conn):
        return await conn.fetchval(
            """
            select  o.organisation_id
            from    organisation o
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            order by random()
            limit   1;
            """
        )

    @staticmethod
    async def _add_team_member(conn, organisation_id, test_case=None):
        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            left join account_organisation_role aor on a.account_id = aor.account_id
            where   aor.account_id is null
            order by random()
            limit   1;
            """
        )

        if test_case == 'team_member_added':
            await conn.execute(
                """
                insert into account_organisation_role(account_id, organisation_id, role_id)
                select $1, $2, 2;
                """,
                account['account_id'],
                organisation_id,
            )
        else:
            await conn.execute(
                """
                delete  from account_organisation_role
                where   organisation_id = $1;
                """,
                organisation_id,
            )

            await conn.execute(
                """
                insert into account_organisation_role(account_id, organisation_id, role_id)
                select $1, $2, 1;
                """,
                account['account_id'],
                organisation_id,
            )

    @pytest.mark.parametrize(
        'test_case',
        [
            'team_member_added',  # action must be created
            'vendor_added',  # action must not be created
        ],
    )
    async def test_team_member_invitation_event(
        self, db_protocol_rollback, test_case
    ):
        conn = db_protocol_rollback.connection

        # clean `event_notification` table
        await truncate_table(conn, 'event_notification')

        organisation_id = await self._get_organisation_id(conn)
        # add account organisation role
        await self._add_team_member(conn, organisation_id, test_case)

        # check event notifications
        event_notifications = await conn.fetch(
            """
            select * from event_notification;
            """
        )

        if test_case == 'team_member_added':
            assert event_notifications
            assert (
                event_notifications[0]['event_name']
                == EventNames.TEAM_MEMBER_INVITED.value
            )
            assert (
                event_notifications[0]['event_type'] == EventTypes.ACTION.value
            )
            assert (
                event_notifications[0]['event_status']
                == EventStatuses.ACTIVE.value
            )
        else:
            assert EventNames.TEAM_MEMBER_INVITED.value not in (
                event['event_name'] for event in event_notifications
            )
