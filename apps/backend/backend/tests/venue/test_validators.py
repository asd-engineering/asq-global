"""
backend.tests.venue.test_validators
"""

import pytest

from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue.validators.allowed_deleted_venue import (
    AllowedDeletedVenue,
)
from backend.apps.venue.validators.protocols import AllowedDeletedVenueProtocol


@pytest.mark.asyncio
class TestAllowedDeletedVenue:
    @staticmethod
    async def _get_extracted_venue_id_protocol(conn, test_case):
        venue_id = None

        if test_case == 'deletion_allowed':
            venue_id = await conn.fetchval(
                """
                select      v.venue_id
                from        "space" s
                join        venue v on s.venue_id = v.venue_id
                left join   booking b on s.space_id = b.space_id
                where       b.booking_id is null
                order       by random()
                limit       1;
                """
            )
        elif test_case == 'venue_has_pending_booking_request':
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                join    "space" s on v.venue_id = s.venue_id
                join    booking b on s.space_id = b.space_id
                where   b.booking_status = 'PENDING'::bookingstatuses
                and     b.booking_type = 'REQUEST'::bookingtypes
                order   by random()
                limit   1;
                """
            )
        elif test_case == 'venue_has_pending_direct_booking':
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                join    "space" s on v.venue_id = s.venue_id
                join    booking b on s.space_id = b.space_id
                where   b.booking_status = 'PENDING'::bookingstatuses
                and     b.booking_type = 'DIRECT'::bookingtypes
                order   by random()
                limit   1;
                """
            )
        elif test_case == 'venue_has_upcoming_paid_booking':
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                join    "space" s on v.venue_id = s.venue_id
                join    booking b on s.space_id = b.space_id
                where   b.booking_status = 'PAID'::bookingstatuses
                and     b.booking_end > now()
                order   by random()
                limit   1;
                """
            )
        elif test_case == 'venue_has_upcoming_booking_payout':
            venue = await conn.fetchrow(
                """
                select  v.venue_id, s.space_id, b.booking_id, o.order_id, o.order_total, b.organisation_id
                from    venue v
                join    "space" s on v.venue_id = s.venue_id
                join    booking b on s.space_id = b.space_id
                join    "order" o on b.booking_id = o.booking_id
                where   b.booking_status = 'PAID'::bookingstatuses
                and     b.booking_end > now()
                order   by random()
                limit   1;
                """
            )
            assert venue
            booking_id = venue['booking_id']
            order_id = venue['order_id']
            order_total = venue['order_total']
            organisation_id = venue['organisation_id']

            await conn.execute(
                """
                update  booking b
                set     booking_end = now() - interval '1 hour'
                ,       booking_start = now() - interval '2 hour'
                where   booking_id = $1;
                """,
                booking_id,
            )

            await conn.execute(
                """
                update  "order" o
                set     order_state = 'PAYOUT_PENDING'::orderstates
                ,       order_status = 'PASSED'::orderstatuses
                where   order_id = $1;
                """,
                order_id,
            )

            invoice_id = await conn.fetchval(
                """
                insert into invoice(invoice_year, invoice_month, invoice_number, invoice_type, order_id)
                select  date_part('year', now())::int
                ,       date_part('month', now())::int
                ,       10
                ,       'PAYOUT'::invoicetypes
                ,       $1
                returning invoice_id;
                """,
                order_id,
            )
            assert invoice_id

            payout = await conn.fetchrow(
                """
                insert into vendor_payout(
                    payment_id, payout_status, total_paid, total_payout, service_fee, iban_number, iban_name,
                    organisation_id, finance_email, recipient_name, invoice_id, order_id
                )
                select  'tk_4588ggg'
                ,       'PENDING'::payoutstatus
                ,       $1
                ,       $1::numeric - 1::numeric
                ,       10
                ,       'NL91ABNA0417164300'
                ,       'Test'
                ,       $2
                ,       'alex@asq.global'
                ,       'Test'
                ,       $3
                ,       $4
                returning *;
                """,
                order_total,
                organisation_id,
                invoice_id,
                order_id,
            )
            venue_id = venue['venue_id']
            assert payout

        assert venue_id
        return ExtractedVenueIdProtocol(venue_id=venue_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'deletion_allowed',
            'venue_has_pending_direct_booking',
            'venue_has_pending_booking_request',
            'venue_has_upcoming_paid_booking',
            'venue_has_upcoming_booking_payout',
        ],
    )
    async def test_allowed_deleted_venue(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        validator = AllowedDeletedVenue()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        extracted_venue_id_protocol = (
            await self._get_extracted_venue_id_protocol(conn, test_case)
        )
        validator.input(extracted_venue_id_protocol)
        assert validator.is_active()

        result = await validator.output()

        assert isinstance(result, AllowedDeletedVenueProtocol)
        assert bool(result.is_allowed) == (test_case == 'deletion_allowed')
