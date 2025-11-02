"""
backend.tests.booking_account.test_create_booking_payer
"""

import pytest
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.conftest import not_raises


@pytest.mark.asyncio
class TestCreatedBookingPayer(GQLReadingMixin):
    """
    Test for the `create_booking_payer` mutation
    """

    GQL_FILE_PATH = 'tests/booking_account/queries/create_booking_payer.gql'

    @staticmethod
    async def _get_booking_with_order(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            booking_id = await conn.fetchval(
                """
                select  b.booking_id
                from    booking b
                left join rel_booking_account rba on b.booking_id = rba.booking_id
                        and rba.relation_type = 'payer'::bookingaccountrelationtypes
                where   b.booking_status = 'PENDING'
                and     rba.account_id is null;
                """
            )
        assert booking_id
        return booking_id

    @pytest.mark.parametrize(
        'phone,expected_error',
        [
            ('+380660001122', pytest.raises(Exception)),
            (
                {
                    'formatted_number': '+380500000000',
                    'region_code': 'UA',
                    'phone_usage_type': 'LOGIN',
                },
                not_raises(Exception),
            ),
        ],
    )
    async def test_mutation_success(
        self,
        ttftt_engine,
        ttftt_engine_context,
        db_connected_protocol,
        phone,
        expected_error,
    ):
        booking_id = await self._get_booking_with_order(db_connected_protocol)
        variables = {
            'input': {
                'full_name': 'John Brown',
                'email': 'a@aaa.com',
                'phone_number': phone,
                'booking_id': booking_id,
            }
        }

        result = await ttftt_engine.execute(
            self._read_gql(), context=ttftt_engine_context, variables=variables
        )

        with expected_error:
            assert not result.get('errors')
            assert result['data']['create_booking_payer']
