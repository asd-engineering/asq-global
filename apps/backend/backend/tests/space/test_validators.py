"""
backend.tests.space.test_validators
"""

import pytest
from pydantic import ValidationError

from backend.apps.calendar.stores.protocols import CalendarProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.apps.space.validators.allowed_deleted_space import (
    AllowedDeletedSpace,
)
from backend.apps.space.validators.completed_updated_space import (
    CompletedUpdatedSpace,
)
from backend.apps.space.validators.protocols import AllowedDeletedSpaceProtocol
from backend.apps.space_category.stores.protocols import (
    SpaceCategoriesProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError


RECORD = {
    'venue_id': 60,
    'space_id': 1,
    'space_name': 'Space Name',
    'internal_name': 'Space Name',
    'space_reference': '101',
    'space_description': 'Custom space description',
    'access_instructions': 'On the corner near shopping mall',
    'booking_limit': 100,
    'space_size': 1,
    'has_discount': True,
    'discount_percentage': 10,
    'discount_description': 'description',
    'wifi_name': 'wifi_name',
    'wifi_code': '123',
    'space_booking_type': 'MANUAL',
    'cancellation_th': 10,
    'book_before_min_th': 30,
    'book_before_max_th': 40,
    'host_approval_th': 10,
    'short_day_price': 50,
    'half_day_price': 100,
    'day_price': 100,
    'full_day_price': 200,
    'service_break': 10,
    'label_id': 1,
    'status': 'APPROVED',
    'space_url': '/sdfsdf/sdfgsd/101',
    'is_active': True,
    'space_availability': [],
}


@pytest.mark.asyncio
class TestCompletedUpdatedSpace:
    @pytest.mark.parametrize(
        'space_categories,expected_error',
        [
            (
                [
                    {
                        'space_id': 1,
                        'has_mandatory': True,
                        'category_id': 1,
                        'category_name': 'Name',
                    }
                ],
                not_raises(NotFoundError),
            ),
            ([], not_raises(NotFoundError)),
            (None, pytest.raises(ValidationError)),
        ],
    )
    async def test_complete_space(self, space_categories, expected_error):
        validator = CompletedUpdatedSpace()

        validator.input(SpaceProtocol(space=SpaceModel(**RECORD)))
        assert not validator.is_active()

        validator.input(CalendarProtocol(calendar=None))
        assert not validator.is_active()

        with expected_error:
            validator.input(
                SpaceCategoriesProtocol(space_categories=space_categories)
            )
            assert validator.is_active()
            result = await validator.output()

            assert isinstance(result, SpaceProtocol)
            assert result.space


@pytest.mark.asyncio
class TestAllowedDeletedSpace:
    @staticmethod
    async def _get_extracted_space_id_protocol(conn, test_case):
        space_id = None

        if test_case == 'deletion_allowed':
            space_id = await conn.fetchval(
                """
                select      s.space_id
                from        "space" s
                left join   booking b on s.space_id = b.space_id
                where       b.booking_id is null
                order       by random()
                limit       1;
                """
            )
        elif test_case == 'space_has_pending_booking_request':
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    booking b on s.space_id = b.space_id
                where   b.booking_status = 'PENDING'::bookingstatuses
                and     b.booking_type = 'REQUEST'::bookingtypes
                order   by random()
                limit   1;
                """
            )
        elif test_case == 'space_has_pending_direct_booking':
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    booking b on s.space_id = b.space_id
                where   b.booking_status = 'PENDING'::bookingstatuses
                and     b.booking_type = 'DIRECT'::bookingtypes
                order   by random()
                limit   1;
                """
            )
        elif test_case == 'space_has_upcoming_paid_booking':
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    booking b on s.space_id = b.space_id
                where   b.booking_status = 'PAID'::bookingstatuses
                and     b.booking_end > now()
                order   by random()
                limit   1;
                """
            )
        elif test_case == 'space_has_upcoming_booking_payout':
            space = await conn.fetchrow(
                """
                select  s.space_id, b.booking_id, o.order_id, o.order_total, b.organisation_id
                from    "space" s
                join    booking b on s.space_id = b.space_id
                join    "order" o on b.booking_id = o.booking_id
                where   b.booking_status = 'PAID'::bookingstatuses
                and     b.booking_end > now()
                order   by random()
                limit   1;
                """
            )
            assert space
            booking_id = space['booking_id']
            order_id = space['order_id']
            order_total = space['order_total']
            organisation_id = space['organisation_id']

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
            space_id = space['space_id']
            assert payout

        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'deletion_allowed',
            'space_has_pending_direct_booking',
            'space_has_pending_booking_request',
            'space_has_upcoming_paid_booking',
            'space_has_upcoming_booking_payout',
        ],
    )
    async def test_allowed_deleted_space(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        validator = AllowedDeletedSpace()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn, test_case)
        )
        validator.input(extracted_space_id_protocol)
        assert validator.is_active()

        result = await validator.output()

        assert isinstance(result, AllowedDeletedSpaceProtocol)
        assert bool(result.is_allowed) == (test_case == 'deletion_allowed')
