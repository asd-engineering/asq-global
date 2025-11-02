"""
backend.tests.test_booking_offer_declining
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
    ExtractedBookingCancellationFieldsProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.declined_booking import DeclinedOfferProposal
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.types import BookingTypes, BookingStatusTypes
from backend.apps.booking.validators.allowed_declining import (
    AllowedBookingOfferDeclining,
)
from backend.apps.booking.validators.protocols import (
    AllowedBookingDecliningProtocol,
)
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.apps.order.stores.specific_order import SpecificOrderByBookingId
from backend.apps.order.types import OrderStateTypes
from backend.main import logger
from backend.tests.conftest import not_raises
from backend.utils.exceptions import ConflictStateError


@pytest.mark.asyncio
@pytest.mark.skip(reason='Not implemented yet')
class TestDeclinedOfferProposal:
    @staticmethod
    async def _get_specific_booking_protocol(db_protocol_rollback):
        conn = db_protocol_rollback.connection
        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            join    organisation o2 on b.organisation_id = o2.organisation_id
            join    account_organisation_role aor on o2.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            where   b.booking_status = 'PENDING'
            and     b.booking_type = 'OFFER'
            limit   1;
            """
        )
        assert booking
        return BookingProtocol(booking=booking)

    @pytest.mark.parametrize(
        'expected_error,is_declining_allowed',
        [
            # Declining is allowed
            (not_raises(ConflictStateError), True),
            # Declining is not allowed
            (pytest.raises(ConflictStateError), False),
        ],
    )
    async def test_declined_offer_proposal(
        self,
        db_protocol_rollback,
        expected_error,
        is_declining_allowed,
    ):
        store = DeclinedOfferProposal()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_booking_cancellation_reason_protocol = (
            ExtractedBookingCancellationFieldsProtocol(reason='Some reason')
        )
        store.input(extracted_booking_cancellation_reason_protocol)
        assert not store.is_active()

        specific_booking_protocol = await self._get_specific_booking_protocol(
            db_protocol_rollback
        )
        store.input(specific_booking_protocol)
        assert not store.is_active()

        allowed_declining_protocol = AllowedBookingDecliningProtocol(
            is_declining_allowed=is_declining_allowed, denial_reasons=[]
        )
        store.input(allowed_declining_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, BookingProtocol)
            assert result.booking.booking_status == 'DECLINED'


# Validators tests
@pytest.mark.asyncio
@pytest.mark.skip(reason='Not implemented yet')
class TestAllowedBookingOfferDeclining:
    @staticmethod
    async def _get_specific_booking_protocol(
        db_protocol_rollback, booking_type, booking_status, order_state
    ):
        conn = db_protocol_rollback.connection
        booking = await conn.fetchrow(
            """
            with _selected_random_booking_id as (
                select  b.booking_id
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                join    order_item oi on b.booking_id = oi.booking_id
                join    rel_booking_account rba on b.booking_id = rba.booking_id
                        and rba.relation_type = 'booker'::bookingaccountrelationtypes
                join    account booker on rba.account_id = booker.account_id
                join    organisation org on b.organisation_id = org.organisation_id
                join    account_organisation_role aor on org.organisation_id = aor.organisation_id
                join    "role" r on aor.role_id = r.role_id
                join    account vendor on aor.account_id = vendor.account_id
                join    venue v on org.organisation_id = v.organisation_id
                join    "space" s on v.venue_id = s.venue_id and s.space_id = b.space_id
                where   booker.email is not null
                order by  random()
                limit 1
            ),
            _updated_booking as (
                update      booking b
                set         booking_type = $1::bookingtypes
                ,           booking_status = $2::bookingstatuses
                from        _selected_random_booking_id b2
                where       b.booking_id = b2.booking_id
                returning   b.*
            ),
            _updated_order as (
                update  "order" o
                set     order_status = $2::varchar::orderstatuses
                ,       order_state = $3::orderstates
                from    _updated_booking b
                where   o.booking_id = b.booking_id
            )
            select  b.*
            from    _updated_booking b;
            """,
            booking_type,
            booking_status,
            order_state,
        )
        assert booking
        booking = BookingModel.model_validate(booking)
        assert booking.booking_type == booking_type
        assert booking_status == booking_status
        return BookingProtocol(booking=booking)

    @pytest.mark.parametrize(
        'is_declining_allowed,booking_type,booking_status,order_state',
        [
            # Valid statuses and states -- declining is allowed
            (
                True,
                BookingTypes.OFFER.value,
                BookingStatusTypes.PENDING.value,
                OrderStateTypes.PAYMENT_PENDING.value,
            ),
            # Booking type is not OFFER -- declining is not allowed
            (
                False,
                BookingTypes.DIRECT.value,
                BookingStatusTypes.PENDING.value,
                OrderStateTypes.PAYMENT_PENDING.value,
            ),
            # Booking status is not PENDING -- declining is not allowed
            (
                False,
                BookingTypes.OFFER.value,
                BookingStatusTypes.PAID.value,
                OrderStateTypes.PAID.value,
            ),
            # Order state is not PAYMENT_PENDING -- declining is not allowed
            (
                False,
                BookingTypes.OFFER.value,
                BookingStatusTypes.PENDING.value,
                OrderStateTypes.PAID.value,
            ),
        ],
    )
    async def test_allowed_booking_offer_declining(
        self,
        db_protocol_rollback,  # conftest fixture
        is_declining_allowed,
        booking_type,
        booking_status,
        order_state,
    ):
        validator = AllowedBookingOfferDeclining()

        specific_booking_protocol = await self._get_specific_booking_protocol(
            db_protocol_rollback, booking_type, booking_status, order_state
        )
        validator.input(specific_booking_protocol)
        assert not validator.is_active()

        booking_id = specific_booking_protocol.booking.booking_id
        extracted_booking_id_protocol = ExtractedBookingIdProtocol(
            booking_id=booking_id
        )
        specific_order = SpecificOrderByBookingId()
        specific_order.input(db_protocol_rollback)
        specific_order.input(extracted_booking_id_protocol)
        specific_order_protocol = await specific_order.output()

        validator.input(specific_order_protocol)
        assert validator.is_active()

        result = await validator.output()
        assert isinstance(result, AllowedBookingDecliningProtocol)
        assert result.is_declining_allowed == is_declining_allowed


# Mutation tests
@pytest.mark.asyncio
@pytest.mark.skip(reason='Not implemented yet')
class TestOfferDeclineByCustomerMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/decline_booking_offer.gql'

    @staticmethod
    async def _get_user_with_booking(conn):
        customer_with_booking = await conn.fetchrow(
            """
            select  a.account_id, o.booking_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    account a on rba.account_id = a.account_id
            where   b.booking_status = 'PENDING'
            and     o.order_state = 'PAYMENT_PENDING'
            order by random()
            limit    1;
            """
        )
        assert customer_with_booking is not None
        account_id = customer_with_booking.get('account_id')
        assert account_id
        booking_id = customer_with_booking.get('booking_id')
        assert booking_id

        # make booking type OFFER
        await conn.execute(
            """
            update booking set booking_type = 'OFFER' where booking_id = $1;
            """,
            booking_id,
        )
        return account_id, booking_id

    @staticmethod
    async def _get_user_account(conn, user_id):
        account = await conn.fetchrow(
            """
            select * from account where account_id = $1;
            """,
            user_id,
        )
        assert account is not None
        return AccountModel.model_validate(account)

    @pytest.mark.parametrize(
        'has_access,expected_error',
        [
            (True, not_raises(Exception)),
            (False, pytest.raises(TypeError)),
        ],
    )
    async def test_booking_declining(
        self,
        db_connected_protocol,  # conftest fixture
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        has_access,
        expected_error,
        account_protocol,  # conftest fixture
    ):
        req = ttftt_engine_context['req']

        async with db_connected_protocol.connection.acquire() as conn:
            booker_id, booking_id = await self._get_user_with_booking(conn)

        if has_access:
            async with db_connected_protocol.connection.acquire() as conn:
                account = await self._get_user_account(conn, booker_id)
        else:
            account = account_protocol.account

        req['account'] = account
        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'booking_id': booking_id, 'reason': 'Some reason'},
        )
        logger.debug(result)
        if has_access:
            assert result['data']['offer_decline_by_customer']
            data = result['data']['offer_decline_by_customer']
            assert data['booking_id'] == booking_id
            assert data['booking_status'] == BookingStatusTypes.DECLINED.value
        else:
            assert result['errors'][0]['status_code'] == 403
