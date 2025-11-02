"""
backend.tests.test_draft_booking_delete
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin


# Query
@pytest.mark.asyncio
class TestDraftBookingDelete(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/draft_booking_delete.gql'

    @staticmethod
    async def _get_customer_account_with_booking(
        db_connected_protocol,
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            record = await conn.fetchrow(
                """
                with     selected_booking as (
                    select  a.account_id, o.booking_id
                    from    "order" o
                    join    booking b on o.booking_id = b.booking_id
                    join    rel_booking_account rba on b.booking_id = rba.booking_id
                            and rba.relation_type = 'booker'::bookingaccountrelationtypes
                    join    account a on rba.account_id = a.account_id
                    where   o.ts_order_cancellation_dl > now()
                    and     b.booking_type != 'OFFER'
                    and     b.booking_start > now()
                    order by random()
                    limit   1
                ),
                updated_booking as (
                update booking
                set    booking_status = 'DRAFT'
                where  booking_id = (select booking_id from selected_booking)
                ),
                updated_order as (
                update "order"
                set    order_status = 'DRAFT'
                where  booking_id = (select booking_id from selected_booking)
                ),
                updated_order_item as (
                update order_item
                set    order_item_status = 'DRAFT'
                where  booking_id = (select booking_id from selected_booking)
                )
                select * from selected_booking;
                """,
            )
            assert record is not None
            account_id = record.get('account_id')
            booking_id = record.get('booking_id')
        return account_id, booking_id

    @staticmethod
    async def _get_user_account(db_connected_protocol, user_id):
        async with db_connected_protocol.connection.acquire() as conn:
            account = await conn.fetchrow(
                """
                select * from account where account_id = $1;
                """,
                user_id,
            )
        assert account is not None
        account = AccountModel(**account)
        return account

    async def test_draft_booking_delete(
        self,
        db_connected_protocol,
        ttftt_engine,
        ttftt_engine_context,
    ):
        req = ttftt_engine_context['req']
        (
            customer_id,
            booking_id,
        ) = await self._get_customer_account_with_booking(
            db_connected_protocol,
        )

        account = await self._get_user_account(
            db_connected_protocol, customer_id
        )

        req['account'] = account
        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'booking_id': booking_id},
        )
        assert result['data']['draft_booking_delete']
