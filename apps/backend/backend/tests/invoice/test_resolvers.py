"""
backend.tests.invoice.test_resolvers
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.apps.invoice.types import InvoiceTypes


@pytest.mark.asyncio
class TestGetBookingInvoicesHistoryQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/invoice/queries/get_booking_invoices_history.gql'

    @staticmethod
    async def _get_booking_id_with_invoices(conn):
        booking = await conn.fetchrow(
            """
            select  b.booking_id
            ,       a.account_id
            ,       o.order_id
            from    booking b
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    account a on rba.account_id = a.account_id
            left join account_organisation_role aor on a.account_id = aor.account_id
            join    "order" o on b.booking_id = o.booking_id
            join    invoice i on o.order_id = i.order_id and i.invoice_type != 'PAYOUT'::invoicetypes
            join    "space" s on b.space_id = s.space_id
            where   aor.account_id is null and o.order_state is not null and o.order_status is not null
            order by random()
            limit   1;
            """
        )
        assert booking is not None
        booking_id = booking.get('booking_id')
        assert booking_id
        account_id = booking.get('account_id')
        assert account_id
        order_id = booking.get('order_id')
        assert order_id

        return booking_id, account_id, order_id

    @staticmethod
    async def _get_customer_account(conn, account_id):
        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            where   a.account_id = $1
            """,
            account_id,
        )
        assert account
        return AccountModel(**account)

    async def test_get_booking_invoices_history_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        db_connected_protocol,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        (
            booking_id,
            account_id,
            order_id,
        ) = await self._get_booking_id_with_invoices(conn)

        async with db_connected_protocol.connection.acquire() as _conn:
            await _conn.execute(
                """
                update  invoice i
                set     invoice_type = 'INVOICE'::invoicetypes
                where   i.order_id = $1;
                """,
                order_id,
            )

        account = await self._get_customer_account(conn, account_id)
        req = ttftt_engine_context['req']
        req['account'] = account
        ttftt_engine_context['req'] = req

        variables = {'booking_id': booking_id}

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables=variables,
        )

        # Check the result of query has been successfully retrieved
        assert result['data']['get_booking_invoices_history']

        results = result['data']['get_booking_invoices_history']
        assert len(results) > 0

        first_invoice = results[0]
        assert first_invoice['invoice_type'] == InvoiceTypes.INVOICE.value
        assert first_invoice['payout_status'] is None


@pytest.mark.asyncio
class TestAllFinanceHistory(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/invoice/queries/all_finance_history.gql'

    @staticmethod
    async def _account_with_organisation(conn):
        record = await conn.fetchrow(
            """
            select  a.*, r.role_type, o.organisation_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    role r on aor.role_id = r.role_id
            join    organisation o on aor.organisation_id = o.organisation_id
            where   r.role_type = 'OWNER'
            order by random()
            limit   1;
            """
        )
        assert record
        return AccountModel(**record)

    @pytest.mark.asyncio
    async def test_all_finance_history_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        # get account with organisation
        account = await self._account_with_organisation(conn)

        # Set up request object with account record
        ttftt_engine_context['req']['account'] = account

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )
        print(result)  # TODO: Remove when this flaky test is fixed
        assert result.get('errors') is None
