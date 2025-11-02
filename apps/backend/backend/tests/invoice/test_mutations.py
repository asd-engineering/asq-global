"""
backend.tests.invoice.test_mutations
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.conftest import not_raises


@pytest.mark.asyncio
class TestResendInvoiceMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/invoice/queries/resend_invoice.gql'

    @staticmethod
    async def _get_account_and_invoice(conn, is_booker, is_payer):
        if is_booker:
            result = await conn.fetchrow(
                """
                select  a.*, i.invoice_id
                from    account a
                join    rel_booking_account rba on a.account_id = rba.account_id
                        and rba.relation_type = 'booker'::bookingaccountrelationtypes
                join    booking b on b.booking_id = rba.booking_id
                join    "order" o on b.booking_id = o.booking_id
                join    invoice i on o.order_id = i.order_id
                order by random()
                limit   1;
                """
            )
        elif is_payer:
            result = await conn.fetchrow(
                """
                select  a.*, i.invoice_id
                from    account a
                join    rel_booking_account rba on a.account_id = rba.account_id
                        and rba.relation_type = 'payer'::bookingaccountrelationtypes
                join    booking b on b.booking_id = rba.booking_id
                join    "order" o on b.booking_id = o.booking_id
                join    invoice i on o.order_id = i.order_id
                order by random()
                limit   1;
                """
            )
        else:
            result = await conn.fetchrow(
                """
                select  a.*, i.invoice_id
                from    account a
                join lateral (
                    select invoice_id
                    from invoice
                    order by random()
                    limit 1
                ) i on true
                left join rel_booking_account rba on a.account_id = rba.account_id
                where   rba.account_id is null
                order by random()
                limit   1;
                """
            )
        assert result
        result_as_dict = dict(result)
        invoice_id = result_as_dict.pop('invoice_id', None)
        assert invoice_id
        account = AccountModel(**result_as_dict)
        assert account
        return account, invoice_id

    @pytest.mark.parametrize(
        'is_booker,is_payer,expected_error',
        [
            # User is a valid booker (has access)
            (True, False, not_raises(Exception)),
            # User is a valid payer (has access)
            (False, True, not_raises(Exception)),
            # User has no access (not a booker and not a payer)
            (False, False, pytest.raises(TypeError)),
        ],
    )
    async def test_resend_invoice_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        is_booker,
        is_payer,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        account, invoice_id = await self._get_account_and_invoice(
            conn, is_booker, is_payer
        )

        req = ttftt_engine_context['req']
        req['account'] = account
        ttftt_engine_context['req'] = req

        with expected_error:
            variables = {'invoice_id': invoice_id}

            result = await ttftt_engine.execute(
                self._read_gql(),
                context=ttftt_engine_context,
                variables=variables,
            )

            assert result['data']['resend_invoice']['result'] == 'OK'
