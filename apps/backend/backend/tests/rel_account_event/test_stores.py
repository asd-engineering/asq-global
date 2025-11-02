"""
backend.tests.rel_account_event.test_stores
"""

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.account.types import UserRoleStates
from backend.apps.event.types import EventNames
from backend.apps.rel_account_event.extractors.protocols import (
    ExtractedUserNotificationPreferencesProtocol,
)
from backend.apps.rel_account_event.stores.all_user_system_notifications import (
    AllUserSystemNotifications,
)
from backend.apps.rel_account_event.stores.created_user_notification_preferences import (
    CreatedUserNotificationPreferences,
)
from backend.apps.rel_account_event.stores.protocols import UserEventsProtocol
from backend.apps.rel_account_event.stores.updated_user_notification_preferences import (
    UpdatedUserNotificationPreferences,
)
from backend.apps.rel_account_event.validators.models import (
    UpdatedUserNotificationModel,
)
from backend.tests.conftest import not_raises, truncate_table
from backend.utils.exceptions import ApiAccessError


@pytest.mark.asyncio
class TestAllUserSystemNotifications:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('account_available', not_raises(Exception)),
            ('no_account_available', pytest.raises(ApiAccessError)),
        ],
    )
    async def test_all_user_system_notifications(
        self,
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
        expected_error,
    ):
        req = make_mocked_request('POST', '/')
        req['account'] = (
            account_protocol.account
            if test_case == 'account_available'
            else None
        )
        store = AllUserSystemNotifications(request=req)

        store.input(db_protocol_rollback)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, UserEventsProtocol)
            assert result.events
            for event in result.events:
                assert event.event_name in EventNames.__members__.values()


@pytest.mark.asyncio
class TestUpdatedUserNotificationPreferences:
    @staticmethod
    async def _get_extracted_user_notification_preferences_protocol(
        conn, account, test_case
    ):
        if test_case == 'account_available_and_has_no_updated_events':
            return ExtractedUserNotificationPreferencesProtocol(
                notifications=[]
            )

        events = await conn.fetch(
            """
            select  rae.event_id
            ,       not rae.is_enabled as is_enabled
            from    rel_account_event rae
            join    account a on a.account_id = rae.account_id
            join    "event" e on e.event_id = rae.event_id
            where   a.account_id = $1::int
            and     case when $2::accountstates = 'BOOKER'::accountstates then e.is_booker else e.is_vendor end
            limit   3;
            """,
            account.account_id,
            account.account_state,
        )
        assert events
        return ExtractedUserNotificationPreferencesProtocol(
            notifications=[
                UpdatedUserNotificationModel(**event) for event in events
            ]
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                'can_update_booker_events',
                not_raises(Exception),
            ),
            (
                'can_update_vendor_events',
                not_raises(Exception),
            ),
            (
                'account_available_and_has_no_updated_events',
                not_raises(Exception),
            ),
            ('no_account_available', pytest.raises(ApiAccessError)),
        ],
    )
    async def test_updated_user_notification_preferences(
        self,
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        account = account_protocol.account

        if test_case == 'can_update_booker_events':
            account.account_state = UserRoleStates.BOOKER
        else:
            account.account_state = UserRoleStates.VENDOR

        req = make_mocked_request('POST', '/')
        req['account'] = (
            account if test_case != 'no_account_available' else None
        )
        account_id = account.account_id

        store = UpdatedUserNotificationPreferences(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_user_notification_preferences_protocol = (
            await self._get_extracted_user_notification_preferences_protocol(
                conn, account, test_case
            )
        )
        store.input(extracted_user_notification_preferences_protocol)
        assert store.is_active()
        updated_event_ids = [
            event.event_id
            for event in extracted_user_notification_preferences_protocol.notifications
        ]

        with expected_error:
            result = await store.output()
            assert isinstance(result, UserEventsProtocol)
            assert bool(result.events) == (
                test_case != 'account_available_and_has_no_updated_events'
            )

            # check selected events were successfully updated
            all_user_events = await conn.fetch(
                """
                select  rae.account_id
                ,       rae.event_id
                ,       e.event_name
                ,       e.email
                ,       e.sms
                ,       rae.is_enabled
                from    rel_account_event rae
                join    account a on a.account_id = rae.account_id
                join    "event" e on e.event_id = rae.event_id
                where   a.account_id = $1;
                """,
                account_id,
            )

            for event in all_user_events:
                if event.get('event_id') in updated_event_ids:
                    assert not event.get('is_enabled')
                else:
                    assert event.get('is_enabled')


@pytest.mark.asyncio
class TestCreatedUserNotificationPreferences:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                'can_create_user_events_for_new_user',
                not_raises(Exception),
            ),
            (
                'can_skip_events_creation_for_existing_user',
                not_raises(Exception),
            ),
            ('no_account_available', pytest.raises(ApiAccessError)),
        ],
    )
    async def test_created_user_notification_preferences(
        self,
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        account_protocol.account.is_created = True

        await truncate_table(conn, 'rel_account_event')

        store = CreatedUserNotificationPreferences()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if test_case == 'no_account_available':
            account_protocol.account = None
        elif test_case == 'can_skip_events_creation_for_existing_user':
            account_protocol.account.is_created = False

        store.input(account_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, UserEventsProtocol)
            assert bool(result.events) == (
                test_case == 'can_create_user_events_for_new_user'
            )
