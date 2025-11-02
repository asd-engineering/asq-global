"""
backend.tests.payment.test_mutations
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.conftest import not_raises
from backend.utils.exceptions import ErrorTypes


@pytest.mark.asyncio
class TestCreatedPaymentLinkMutation(GQLReadingMixin):
    """
    Test for the `create_payment_link` mutation
    """

    GQL_FILE_PATH = 'tests/payment/queries/create_payment_link.gql'

    @staticmethod
    async def _get_booking_with_order(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            booking_id = await conn.fetchval(
                """
                select  b.booking_id
                from    booking b
                join    rel_booking_account rba on b.booking_id = rba.booking_id
                        and rba.relation_type = 'booker'::bookingaccountrelationtypes
                join    "order" o on b.booking_id = o.booking_id
                join    account a on rba.account_id = a.account_id
                where   b.booking_status = 'PENDING'
                and     o.ts_order_cancellation_dl is not null
                and     o.order_state is not null;
                """
            )
        assert booking_id
        return booking_id

    @staticmethod
    async def _get_account(db_connected_protocol, booking_id):
        async with db_connected_protocol.connection.acquire() as conn:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                join    rel_booking_account rba on a.account_id = rba.account_id
                join    booking b on rba.booking_id = b.booking_id
                where   b.booking_id = $1
                limit   1;
                """,
                booking_id,
            )
            assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'is_booking_invalid,variables,errors,expected_error',
        [
            # Valid booking ID
            (
                False,
                {
                    'input': {
                        'redirect_url': 'https://backend.dev.asq.global/api/payment/status/alter/',
                    }
                },
                None,
                not_raises(Exception),
            ),
            # Invalid booking ID
            (
                True,
                {
                    'input': {
                        'redirect_url': 'https://backend.dev.asq.global/api/payment/status/alter/',
                    }
                },
                [
                    {
                        'status_code': 404,
                        'error_type': ErrorTypes.GENERAL.value,
                        'entity': 'order',
                        'key': None,
                        'text': 'Object not found in the database',
                        'meta': {'booking_id': 999999},
                    }
                ],
                pytest.raises(TypeError),
            ),
        ],
    )
    async def test_mutation_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        is_booking_invalid,
        variables,
        errors,
        expected_error,
        no_real_mollie_payment_creation,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        redis,  # conftest fixture
        account_protocol,  # conftest fixture
    ):
        booking_id = (
            999999
            if is_booking_invalid
            else await self._get_booking_with_order(db_connected_protocol)
        )

        account = (
            account_protocol.account
            if is_booking_invalid
            else await self._get_account(db_connected_protocol, booking_id)
        )

        req = ttftt_engine_context['req']
        req['account'] = account
        ttftt_engine_context['req'] = req
        ttftt_engine_context['app']['redis'] = redis

        variables['input']['booking_id'] = booking_id
        result = await ttftt_engine.execute(
            self._read_gql(), context=ttftt_engine_context, variables=variables
        )
        result_errors = result.get('errors')

        if result_errors:
            result_errors[0].pop('uuid')

        assert result_errors == errors

        with expected_error:
            # Checks the result of query has been successfully retrieved
            assert (
                result['data']['create_payment_link']['payment_link']
                == no_real_mollie_payment_creation.checkout_url
            )
