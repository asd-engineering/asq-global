"""
backend.tests.organisation_reliability_rating.test_stores
"""

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.account.models import AccountModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.organisation.models import OrganisationModel
from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.apps.organisation_reliability_rating.stores.created_organisation_reliability_rating import (
    CreatedOrganisationReliabilityRating,
)
from backend.apps.organisation_reliability_rating.stores.specific_organisation_rating import (
    SpecificOrganisationRatingBySpaceId,
    SpecificOrganisationRatingByVenueId,
)
from backend.apps.organisation_reliability_rating.stores.updated_organisation_rating import (
    UpdatedOrganisationRating,
)
from backend.apps.organisation_reliability_rating.stores.protocols import (
    OrganisationRatingProtocol,
)
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.tests.conftest import not_raises, truncate_table
from backend.utils.exceptions import ConflictStateError


@pytest.mark.asyncio
class TestCreatedOrganisationReliabilityRating:
    @staticmethod
    async def _get_organisation_protocol(conn, test_case):
        organisation = None

        if test_case == 'rating_created':
            organisation = await conn.fetchrow(
                """
                select * from organisation order by random() limit 1;
                """
            )
            assert organisation

        return OrganisationProtocol(
            organisation=OrganisationModel(**organisation)
            if organisation
            else None
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('rating_created', not_raises(Exception)),
            ('no_organisation_provided', pytest.raises(ConflictStateError)),
        ],
    )
    async def test_created_organisation_reliability_rating(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'organisation_reliability_rating')

        store = CreatedOrganisationReliabilityRating()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        organisation_protocol = await self._get_organisation_protocol(
            conn, test_case
        )
        store.input(organisation_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, OrganisationRatingProtocol)
            assert result.rating.organisation_id
            assert result.rating.score == 10

            ratings = await conn.fetch(
                """
                select * from organisation_reliability_rating;
                """
            )
            assert len(ratings) == 1
            assert (
                ratings[0]['organisation_id'] == result.rating.organisation_id
            )
            assert ratings[0]['score'] == result.rating.score


@pytest.mark.asyncio
class TestUpdatedOrganisationRating:
    @staticmethod
    async def _get_booking(conn):
        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    account booker on booker.account_id = rba.account_id
            join    organisation o2 on b.organisation_id = o2.organisation_id
            join    account_organisation_role aor on booker.account_id = aor.account_id
            join    account vendor on vendor.account_id = aor.account_id
            join    organisation_reliability_rating orr on o2.organisation_id = orr.organisation_id
            where   booking_status = 'PAID'::bookingstatuses
            and     booking_type = 'DIRECT'::bookingtypes
            and     o.order_state is not null
            and     orr.score between 2 and 8
            limit   1;
            """
        )
        assert booking
        return dict(booking)

    @staticmethod
    async def _get_account(conn, booking_id, test_case):
        if test_case != 'account_is_not_a_booking_vendor':
            account = await conn.fetchrow(
                """
                select  a.*
                ,       o.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    booking b on o.organisation_id = b.organisation_id
                where   b.booking_id = $1
                limit   1;
                """,
                booking_id,
            )
        else:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    booking b on o.organisation_id = b.organisation_id
                where   b.booking_id != $1
                and     o.organisation_id != (
                            select  b2.organisation_id
                            from    booking b2
                            where   b2.booking_id = $1
                        )
                order   by random()
                limit   1;
                """,
                booking_id,
            )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('organisation_rating_decreased', not_raises(Exception)),
            (
                'organisation_rating_is_already_0_before_decreasing',
                not_raises(Exception),
            ),
            ('organisation_rating_increased', not_raises(Exception)),
            (
                'organisation_rating_is_already_10_before_increasing',
                not_raises(Exception),
            ),
            ('account_is_not_a_booking_vendor', not_raises(Exception)),
            ('rating_change_skipped', not_raises(Exception)),
            ('no_booking', pytest.raises(ConflictStateError)),
            ('no_account', pytest.raises(ConflictStateError)),
        ],
    )
    async def test_decreased_organisation_rating(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        booking = await self._get_booking(conn)
        booking_id = booking['booking_id']
        organisation_id = booking['organisation_id']
        req['account'] = (
            await self._get_account(conn, booking_id, test_case)
            if test_case != 'no_account'
            else None
        )

        # get initial organisation rating
        initial_rating = await conn.fetchrow(
            """
            select * from organisation_reliability_rating where organisation_id = $1;
            """,
            organisation_id,
        )
        assert initial_rating
        initial_score = initial_rating['score']

        store = UpdatedOrganisationRating(
            request=req,
            is_increased=test_case
            in (
                'organisation_rating_increased',
                'organisation_rating_is_already_10_before_increasing',
            ),
        )

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if test_case == 'rating_change_skipped':
            booking['origin_id'] = 1
        booking_protocol = BookingProtocol(
            booking=booking if test_case != 'no_booking' else None
        )
        store.input(booking_protocol)
        assert store.is_active()

        if test_case in (
            'organisation_rating_is_already_0_before_decreasing',
            'organisation_rating_is_already_10_before_increasing',
        ):
            score = (
                0
                if test_case
                == 'organisation_rating_is_already_0_before_decreasing'
                else 10
            )

            initial_rating = await conn.fetchrow(
                """
                update organisation_reliability_rating set score = $2::int where organisation_id = $1::int returning *;
                """,
                organisation_id,
                score,
            )
            initial_score = initial_rating['score']

        with expected_error:
            result = await store.output()
            assert isinstance(result, OrganisationRatingProtocol)

            if test_case == 'account_is_not_a_booking_vendor':
                assert not result.rating
            else:
                if test_case == 'organisation_rating_increased':
                    expected_score = initial_score + 2
                else:
                    expected_score = initial_score - 2

                if test_case in (
                    'organisation_rating_is_already_0_before_decreasing',
                    'organisation_rating_is_already_10_before_increasing',
                    'rating_change_skipped',
                ):
                    expected_score = initial_score

                assert result.rating.organisation_id == organisation_id
                assert result.rating.score == expected_score


@pytest.mark.asyncio
class TestSpecificOrganisationRatingBySpaceId:
    @staticmethod
    async def _get_extracted_space_id_protocol(conn):
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    organisation_reliability_rating orr on o.organisation_id = orr.organisation_id
            order by random()
            limit   1;
            """
        )
        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    async def test_specific_organisation_rating_by_space_id(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        store = SpecificOrganisationRatingBySpaceId()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn)
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, OrganisationRatingProtocol)
        assert result.rating.score is not None

        organisation_id = await conn.fetchval(
            """
            select  o.organisation_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            where   s.space_id = $1;
            """,
            extracted_space_id_protocol.space_id,
        )
        assert result.rating.organisation_id == organisation_id


@pytest.mark.asyncio
class TestSpecificOrganisationRatingByVenueId:
    @staticmethod
    async def _get_extracted_venue_id_protocol(conn):
        venue_id = await conn.fetchval(
            """
            select  v.venue_id
            from    venue v
            join    organisation o on v.organisation_id = o.organisation_id
            join    organisation_reliability_rating orr on o.organisation_id = orr.organisation_id
            order by random()
            limit   1;
            """
        )
        assert venue_id
        return ExtractedVenueIdProtocol(venue_id=venue_id)

    async def test_specific_organisation_rating_by_venue_id(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        store = SpecificOrganisationRatingByVenueId()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_venue_id_protocol = (
            await self._get_extracted_venue_id_protocol(conn)
        )
        store.input(extracted_venue_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, OrganisationRatingProtocol)
        assert result.rating.score is not None

        organisation_id = await conn.fetchval(
            """
            select  o.organisation_id
            from    venue v
            join    organisation o on v.organisation_id = o.organisation_id
            where   v.venue_id = $1;
            """,
            extracted_venue_id_protocol.venue_id,
        )
        assert result.rating.organisation_id == organisation_id
