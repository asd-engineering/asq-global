"""
backend.tests.test_check_refund
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.apps.order.types import OrderStatusTypes


@pytest.mark.asyncio
class TestCheckRefund(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/check_refund.gql'

    @staticmethod
    async def _get_customer_account_with_booking(
        db_connected_protocol, order_status
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            record = await conn.fetchrow(
                """
                select  booker.account_id, o.booking_id
                from    "order" o
                join    booking b on o.booking_id = b.booking_id
                join    rel_booking_account rba on b.booking_id = rba.booking_id
                        and rba.relation_type = 'booker'::bookingaccountrelationtypes
                join    account booker on rba.account_id = booker.account_id
                join    organisation org on b.organisation_id = org.organisation_id
                join    venue v on org.organisation_id = v.venue_id
                join    account_organisation_role aor on org.organisation_id = aor.organisation_id
                join    "role" r on aor.role_id = r.role_id
                join    account vendor on aor.account_id = vendor.account_id
                where   o.order_status = $1::orderstatuses
                and     b.booking_status = $1::text::bookingstatuses
                and     o.ts_order_cancellation_dl > now()
                and     b.booking_type != 'OFFER'
                and     b.booking_start > now()
                order by random()
                limit    1;
                """,
                order_status.value,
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

    @pytest.mark.parametrize(
        'order_status,expected_refund',
        [
            # Order status `PAID` and refund allowed
            (OrderStatusTypes.PAID, True),
            # Order status is not `PAID` - refund is not allowed
            (OrderStatusTypes.CANCELLED, False),
        ],
    )
    async def test_booking_declining(
        self,
        db_connected_protocol,
        ttftt_engine,
        ttftt_engine_context,
        order_status,
        expected_refund,
    ):
        req = ttftt_engine_context['req']
        (
            customer_id,
            booking_id,
        ) = await self._get_customer_account_with_booking(
            db_connected_protocol, order_status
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
        assert result['data']['check_refund']
        data = result['data']['check_refund']
        assert data['is_available'] == expected_refund
        assert bool(data['refund_total']) == expected_refund
        assert data['refund_currency'] != expected_refund
