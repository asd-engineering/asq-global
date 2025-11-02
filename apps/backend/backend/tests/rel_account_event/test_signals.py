"""
backend.tests.rel_account_event.test_signals
"""

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.rel_account_event.models import UserEventModel
from backend.apps.rel_account_event.signals.listed import Listed
from backend.apps.rel_account_event.stores.protocols import UserEventsProtocol


@pytest.mark.asyncio
class TestSignals:
    @staticmethod
    async def _get_all_user_system_notifications_protocol(conn, account_id):
        events = await conn.fetch(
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
        return UserEventsProtocol(
            events=[UserEventModel(**event) for event in events]
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,output_protocol_class',
        [
            (
                Listed,
                '_get_all_user_system_notifications_protocol',
                GraphOutroProtocol,
            ),
        ],
    )
    async def test_signals(
        self,
        signal_class,
        protocol_func,
        db_protocol_rollback,  # conftest fixture
        output_protocol_class,
        account_protocol,  # conftest_fixture
    ):
        conn = db_protocol_rollback.connection
        signal_ = signal_class()
        account_id = account_protocol.account.account_id

        input_protocol = await getattr(self, protocol_func)(conn, account_id)
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, output_protocol_class)
        assert hasattr(result, 'response')
        assert hasattr(result, 'is_ready')
        assert result.is_ready
