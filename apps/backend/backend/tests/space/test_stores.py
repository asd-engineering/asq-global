"""
backend.tests.space.test_stores
"""

import enum

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.account.models import AccountModel
from backend.apps.account.types import LocaleType
from backend.apps.base.extractors.protocols import (
    ExtractedPaginationProtocol,
    ExtractedLocaleProtocol,
)
from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.base.validators.models import PaginationModel
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarRequestFieldsProtocol,
)
from backend.apps.calendar.validators.models import CalendarRequestFields
from backend.apps.collection.extractors.extracted_collection_id import (
    ExtractedCollectionIdProtocol,
)
from backend.apps.organisation_reliability_rating.models import (
    OrganisationRatingModel,
)
from backend.apps.organisation_reliability_rating.stores.protocols import (
    OrganisationRatingProtocol,
)
from backend.apps.slug.validators.protocols import SlugLevelsProtocol
from backend.apps.space.extractors.protocols import (
    ExtractedSpaceFieldsProtocol,
    ExtractedSpaceSlugsProtocol,
    ExtractedSpaceIdsProtocol,
    ExtractedVenueSpacesRequestProtocol,
)
from backend.apps.space.extractors.protocols import (
    ExtractedSpaceIdProtocol,
    ExtractedSpaceUpdateFieldsProtocol,
    ExtractedSpaceSeoProtocol,
)
from backend.apps.space.stores.spaces import (
    AllVenueSpaces,
    SpacesBySlug,
    SpacesById,
    AllCollectionSpaces,
    AllActiveSpaces,
)
from backend.apps.space.stores.protocols import (
    SpaceProtocol,
    SpacesProtocol,
    CollectionSpacesProtocol,
    SpaceSeoProtocol,
    SpaceSeoExtraProtocol,
    SpaceFaqsProtocol,
)
from backend.apps.space.stores.created_space import CreatedSpace
from backend.apps.space.stores.deleted_space import DeletedSpace
from backend.apps.space.stores.removed_favorite_space import (
    RemovedFavoriteSpace,
)
from backend.apps.space.stores.specific_space import (
    SpecificSpaceById,
    SpecificCalendarSpace,
    SpecificSpaceByBooking,
)
from backend.apps.space.stores.specific_space import SpecificSpaceBySlug
from backend.apps.space.stores.specific_space_faqs import SpecificSpaceFaqs
from backend.apps.space.stores.specific_space_seo import SpecificSpaceSeo
from backend.apps.space.stores.specific_space_seo_extra import (
    SpecificSpaceSeoExtra,
)
from backend.apps.space.stores.updated_space import UpdatedSpace
from backend.apps.space.stores.protocols import FavoredSpaceProtocol
from backend.apps.space.stores.favored_space import FavoredSpace
from backend.apps.space.stores.customer_favorite_spaces import (
    CustomerFavoriteSpaces,
)
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.updated_space_seo import UpdatedSpaceSeo
from backend.apps.space.validators.models import (
    SpaceUpdateInputModel,
    SpaceInputModel,
    SpaceSeoInputModel,
)
from backend.apps.space.validators.protocols import AllowedDeletedSpaceProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.main import settings
from backend.tests.conftest import not_raises, truncate_table
from backend.utils.exceptions import (
    NotFoundError,
    ConflictStateError,
    ApiAccessError,
)


RAW_SPACE_DATA = {
    'venue_id': 60,
    'internal_name': 'Custom name',
    'space_description': 'Custom space description',
    'access_instructions': 'On the corner near shopping mall',
    'booking_limit': 100,
    'space_size': 30,
    'has_discount': True,
    'discount_percentage': None,
    'discount_description': None,
    'wifi_name': 'WIFI',
    'wifi_code': None,
    'space_booking_type': 'MANUAL',
    'cancellation_th': None,
    'book_before_min_th': 30,
    'host_approval_th': None,
    'short_day_price': 10.0,
    'half_day_price': 15.0,
    'day_price': 20.0,
    'full_day_price': 25.0,
    'service_break': 30,
    'preparation_time': 30,
    'label_id': 1,
    'categories': [{'category_id': 1, 'has_mandatory': False}],
    'is_afterpay_allowed': False,
    'min_guests': 5,
    'max_guests': 30,
}


@pytest.mark.asyncio
class TestAllVenueSpaces:
    @staticmethod
    async def _get_venue_id(conn):
        # get venue ID with at least two spaces
        venue_id = await conn.fetchval(
            """
            select  v.venue_id
            from    venue v
            join    "space" s on v.venue_id = s.venue_id
            where   v.is_active = true
            group   by v.venue_id
            having  count(s.space_id) > 2
            limit   1;
            """
        )
        assert venue_id
        return venue_id

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('all_venue_spaces_with_venue_id_protocol', not_raises(Exception)),
            ('all_venue_spaces_are_soft_deleted', not_raises(Exception)),
            ('user_has_favorites', not_raises(Exception)),
            (
                'all_venue_spaces_with_venue_spaces_protocol',
                not_raises(Exception),
            ),
            (
                'only_active_venue_spaces_with_venue_spaces_protocol',
                not_raises(Exception),
            ),
            (
                'invalid_venue_id_in_venue_protocol',
                pytest.raises(NotFoundError),
            ),
            (
                'invalid_venue_id_in_venue_spaces_protocol',
                pytest.raises(NotFoundError),
            ),
        ],
    )
    async def test_all_venue_spaces(
        self,
        account_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        account = account_protocol.account
        account_id = account.account_id
        req = make_mocked_request('POST', '/')
        req['account'] = account if test_case == 'user_has_favorites' else None

        store = AllVenueSpaces(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        venue_id = (
            999999
            if test_case
            in (
                'invalid_venue_id_in_venue_protocol',
                'invalid_venue_id_in_venue_spaces_protocol',
            )
            else await self._get_venue_id(conn)
        )

        if test_case in (
            'all_venue_spaces_with_venue_id_protocol',
            'invalid_venue_id_in_venue_protocol',
            'all_venue_spaces_are_soft_deleted',
        ):
            store.input(ExtractedVenueIdProtocol(venue_id=venue_id))
        else:
            extracted_venue_spaces_request_protocol = (
                ExtractedVenueSpacesRequestProtocol(
                    venue_id=venue_id,
                    show_all_spaces=test_case
                    != 'only_active_venue_spaces_with_venue_spaces_protocol',
                )
            )
            store.input(extracted_venue_spaces_request_protocol)
        assert store.is_active()

        expected_spaces_number = await conn.fetchval(
            """
            select  count(1)
            from    "space"
            where   venue_id = $1
            and     is_deleted = false;
            """,
            venue_id,
        )

        if test_case == 'all_venue_spaces_are_soft_deleted':
            await conn.execute(
                """
                update  "space" s
                set     is_deleted = true
                where   s.venue_id = $1;
                """,
                venue_id,
            )

        favorite_space_id = None
        if test_case == 'user_has_favorites':
            favorite_space_id = await conn.fetchval(
                """
                insert into rel_account_favorite_space(account_id, space_id)
                select  $1, s.space_id
                from    "space" s
                where   s.venue_id = $2
                limit   1
                returning space_id;
                """,
                account_id,
                venue_id,
            )

        if test_case not in (
            'invalid_venue_id_in_venue_protocol',
            'invalid_venue_id_in_venue_spaces_protocol',
        ):
            space_ids = await conn.fetch(
                """
                select  s.space_id
                from    "space" s
                where   s.venue_id = $1;
                """,
                venue_id,
            )
            assert space_ids
            first_space_id = space_ids[0]
            space_ids.remove(first_space_id)

            if (
                test_case
                == 'only_active_venue_spaces_with_venue_spaces_protocol'
            ):
                # deactivate all spaces except one
                await conn.execute(
                    """
                    update  "space" s
                    set     is_active = false
                    where   s.space_id = any($1::int[]);
                    """,
                    [space_id['space_id'] for space_id in space_ids],
                )
                await conn.execute(
                    """
                    update  "space" s
                    set     is_active = true
                    where   s.space_id = $1;
                    """,
                    first_space_id['space_id'],
                )
                expected_spaces_number = 1

        with expected_error:
            result = await store.output()
            assert isinstance(result, SpacesProtocol)

            if test_case == 'all_venue_spaces_are_soft_deleted':
                assert not result.spaces
            else:
                assert result.spaces

                if test_case not in (
                    'invalid_venue_id_in_venue_protocol',
                    'invalid_venue_id_in_venue_spaces_protocol',
                ):
                    # check the returned spaces list contain correct number of spaces
                    # https://asq.atlassian.net/browse/WM-2230
                    assert len(result.spaces) == expected_spaces_number

                for space in result.spaces:
                    assert space.min_guests == await conn.fetchval(
                        """
                        select  min(sc.min_guests)
                        from    space_configuration sc
                        where   sc.space_id = $1;
                        """,
                        space.space_id,
                    )
                    assert space.max_guests == await conn.fetchval(
                        """
                        select  max(sc.max_guests)
                        from    space_configuration sc
                        where   sc.space_id = $1;
                        """,
                        space.space_id,
                    )
                    assert space.is_favorite == (
                        space.space_id == favorite_space_id
                        and test_case == 'user_has_favorites'
                    )


@pytest.mark.asyncio
class TestAllCollectionSpaces:
    @staticmethod
    async def _get_extracted_collection_id_protocol(conn, test_case):
        if test_case in ('collection_with_spaces', 'filter_by_venue'):
            collection_id = await conn.fetchval(
                """
                select  c.collection_id
                from    collection c
                join    rel_organisation_collection roc on c.collection_id = roc.collection_id
                join    organisation o on roc.organisation_id = o.organisation_id
                join    venue v on o.organisation_id = v.organisation_id
                join    "space" s on v.venue_id = s.venue_id
                where   s.is_active is true
                order by random()
                limit   1;
                """
            )
        else:
            collection_id = await conn.fetchval(
                """
                select  c.collection_id
                from    collection c
                order by random()
                limit   1;
                """
            )
            await conn.execute(
                """
                with organisations as (
                    select  o.organisation_id
                    from    organisation o
                    join    rel_organisation_collection roc on o.organisation_id = roc.organisation_id
                    join    collection c on roc.collection_id = c.collection_id
                    where   c.collection_id = $1
                )
                delete
                from    venue v
                where   v.organisation_id in (select organisation_id from organisations);
                """,
                collection_id,
            )
        assert collection_id
        return ExtractedCollectionIdProtocol(collection_id=collection_id)

    @staticmethod
    async def _get_extracted_venue_id_protocol(conn, collection_id, test_case):
        venue_id = None

        if test_case == 'filter_by_venue':
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                join    "space" s on v.venue_id = s.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    rel_organisation_collection roc on o.organisation_id = roc.organisation_id
                join    collection c on roc.collection_id = c.collection_id
                where   c.collection_id = $1
                and     s.is_active is true
                order by random()
                limit   1;
                """,
                collection_id,
            )
            assert venue_id
        return ExtractedVenueIdProtocol(venue_id=venue_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'collection_with_spaces',
            'collection_without_spaces',
            'filter_by_venue',
        ],
    )
    async def test_all_collection_spaces(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = AllCollectionSpaces()

        pagination = {'page': 1, 'size': settings.PAGINATION_DEFAULT_PAGE_SIZE}

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_collection_id_protocol = (
            await self._get_extracted_collection_id_protocol(conn, test_case)
        )
        store.input(extracted_collection_id_protocol)
        assert not store.is_active()
        collection_id = extracted_collection_id_protocol.collection_id

        extracted_venue_id_protocol = (
            await self._get_extracted_venue_id_protocol(
                conn, collection_id, test_case
            )
        )
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()
        venue_id = extracted_venue_id_protocol.venue_id

        extracted_pagination_protocol = ExtractedPaginationProtocol(
            pagination=PaginationModel(**pagination)
        )
        store.input(extracted_pagination_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CollectionSpacesProtocol)
        assert bool(result.result) == (
            test_case in ('collection_with_spaces', 'filter_by_venue')
        )
        assert result.page
        assert result.size
        assert result.total_pages

        for space in result.result:
            assert space.min_guests == await conn.fetchval(
                """
                select  min(sc.min_guests)
                from    space_configuration sc
                where   sc.space_id = $1;
                """,
                space.space_id,
            )
            assert space.max_guests == await conn.fetchval(
                """
                select  max(sc.max_guests)
                from    space_configuration sc
                where   sc.space_id = $1;
                """,
                space.space_id,
            )

        if test_case == 'filter_by_venue':

            def check_venue_id(space):
                return space.venue_id == venue_id

            assert all(list(map(check_venue_id, result.result)))


class SpecificSpaceTestCase(enum.Enum):
    VALID_SPACE_AND_USER_IS_NOT_OWNER = enum.auto()
    INVALID_SPACE = enum.auto()
    VALID_SPACE_AND_USER_IS_VENDOR = enum.auto()
    VALID_SPACE_AND_USER_IS_MANAGER = enum.auto()
    DELETED_SPACE = enum.auto()


@pytest.mark.asyncio
class TestSpecificSpaceById:
    @staticmethod
    async def _get_space_and_owner(conn, test_case):
        account_id = 0
        space_id = 999999

        if test_case in (
            SpecificSpaceTestCase.VALID_SPACE_AND_USER_IS_NOT_OWNER,
            SpecificSpaceTestCase.VALID_SPACE_AND_USER_IS_VENDOR,
            SpecificSpaceTestCase.VALID_SPACE_AND_USER_IS_MANAGER,
        ):
            space_with_owner = await conn.fetchrow(
                """
                select  s.space_id, a.account_id, o.organisation_id
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    "role" r on aor.role_id = r.role_id
                join    account a on aor.account_id = a.account_id
                join    image i on a.account_id = i.entity_id and i.entity_type = 'ACCOUNT'::imageentitytypes
                join    image i2 on s.space_id = i2.entity_id and i2.entity_type = 'SPACE'::imageentitytypes
                where   r.role_type = 'OWNER'::roletype
                order by random()
                limit 1;
                """
            )
            assert space_with_owner
            space_id = space_with_owner['space_id']

            if (
                test_case
                == SpecificSpaceTestCase.VALID_SPACE_AND_USER_IS_VENDOR
            ):
                account_id = space_with_owner['account_id']
            if (
                test_case
                == SpecificSpaceTestCase.VALID_SPACE_AND_USER_IS_MANAGER
            ):
                account_id = await conn.fetchval(
                    """
                    insert into account_organisation_role(account_id, organisation_id, role_id)
                    values(
                        (
                            select  a.account_id
                            from    account a
                            left join account_organisation_role aor on a.account_id = aor.account_id
                            where   aor.account_id is null
                            order by random()
                            limit   1
                        ),
                        $1,
                        (select role_id from "role" where role_type = 'VENUE_MANAGER'::roletype)
                    )
                    returning account_id;
                    """,
                    space_with_owner['organisation_id'],
                )
        return space_id, account_id

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                SpecificSpaceTestCase.VALID_SPACE_AND_USER_IS_NOT_OWNER,
                not_raises(Exception),
            ),
            (
                SpecificSpaceTestCase.VALID_SPACE_AND_USER_IS_VENDOR,
                not_raises(Exception),
            ),
            (
                SpecificSpaceTestCase.VALID_SPACE_AND_USER_IS_MANAGER,
                not_raises(Exception),
            ),
            (
                SpecificSpaceTestCase.INVALID_SPACE,
                pytest.raises(NotFoundError),
            ),
            (
                SpecificSpaceTestCase.DELETED_SPACE,
                pytest.raises(NotFoundError),
            ),
        ],
    )
    async def test_specific_space_by_id(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        specific_space = SpecificSpaceById()

        specific_space.input(db_protocol_rollback)
        assert not specific_space.is_active()

        space_id, account_id = await self._get_space_and_owner(conn, test_case)
        await conn.execute(
            """
            update  "space" s
            set     space_description = 'Space description'
            where   s.space_id = $1;
            """,
            space_id,
        )

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        specific_space.input(extracted_space_id_protocol)
        assert not specific_space.is_active()

        extracted_account_id_protocol = ExtractedAccountIdProtocol(
            account_id=account_id
        )
        specific_space.input(extracted_account_id_protocol)
        assert specific_space.is_active()

        if test_case == SpecificSpaceTestCase.DELETED_SPACE:
            await conn.execute(
                """
                update  "space" s
                set     is_deleted = true
                where   s.space_id = $1;
                """,
                space_id,
            )

        with expected_error:
            result = await specific_space.output()

            assert isinstance(result, SpaceProtocol)
            assert result.space
            assert result.space.space_images

            # check the parent organisation VAT rate is in response
            assert result.space.vat_rate is not None

            # check the space prices are original
            space_day_price = await conn.fetchval(
                """
                select day_price::float from "space" where space_id = $1;
                """,
                extracted_space_id_protocol.space_id,
            )
            assert space_day_price
            assert result.space.day_price == space_day_price

            # check there is a vendor's avatar link in the response
            assert result.space.host_avatar_link

            # https://asq.atlassian.net/browse/WM-2250
            # check the is_current_user_owner field
            assert (
                not result.space.is_current_user_owner
                if test_case
                in (
                    SpecificSpaceTestCase.VALID_SPACE_AND_USER_IS_NOT_OWNER,
                    SpecificSpaceTestCase.INVALID_SPACE,
                )
                else result.space.is_current_user_owner
            )

            assert result.space.space_description


@pytest.mark.asyncio
class TestSpecificSpaceBySlug:
    @staticmethod
    async def _get_specific_slug_levels_protocol(conn, test_case):
        if test_case == 'invalid_space_slug':
            return SlugLevelsProtocol(slug={'slug': '/12345678/random/102'})

        venue = await conn.fetchrow(
            """
            select  v.venue_hash, v.venue_slug, s.space_reference, s.space_id, true as is_new
            from    venue v
            join    "space" s on v.venue_id = s.venue_id
            join    image i on i.entity_id = s.space_id and i.entity_type = 'SPACE'::imageentitytypes
            limit   1;
            """
        )
        assert venue
        venue_hash = venue.get('venue_hash')
        venue_slug = venue.get('venue_slug')
        space_reference = venue.get('space_reference')
        space_id = venue.get('space_id')

        if test_case == 'deleted_space':
            await conn.execute(
                """
                update  "space" s
                set     is_deleted = true
                where   s.space_id = $1;
                """,
                space_id,
            )

        return SlugLevelsProtocol(
            slug={'slug': f'/{venue_hash}/{venue_slug}/{space_reference}'}
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_space_slug', not_raises(Exception)),
            ('invalid_space_slug', pytest.raises(NotFoundError)),
            ('deleted_space', not_raises(Exception)),
        ],
    )
    async def test_specific_space_by_slug(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        specific_space = SpecificSpaceBySlug()

        specific_space.input(db_protocol_rollback)
        assert not specific_space.is_active()

        specific_space.input(ExtractedAccountIdProtocol(account_id=0))
        assert not specific_space.is_active()

        slug_levels_protocol = await self._get_specific_slug_levels_protocol(
            conn, test_case
        )
        specific_space.input(slug_levels_protocol)
        assert specific_space.is_active()

        with expected_error:
            result = await specific_space.output()

            assert isinstance(result, SpaceProtocol)
            assert result.space
            assert result.space.space_images

            # check the parent organisation VAT rate is in response
            assert result.space.vat_rate is not None

            # check the space prices are with the service fee included
            space_details = await conn.fetchrow(
                """
                select  s.day_price::float
                ,       o.service_fee
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                where   v.venue_hash = $1
                and     s.space_reference = $2;
                """,
                slug_levels_protocol.slug.venue_hash,
                slug_levels_protocol.slug.space_reference,
            )
            assert space_details
            space_day_price = space_details['day_price']
            service_fee = space_details['service_fee']
            assert (
                result.space.day_price
                == space_day_price * (100 + service_fee) / 100
            )
            assert result.space.is_new


@pytest.mark.asyncio
class TestSpecificSpaceByBooking:
    @staticmethod
    async def _get_booking(conn):
        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            where   s.is_active = true
            order   by random()
            limit   1;
            """
        )
        assert booking
        return booking

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_booking', not_raises(Exception)),
            ('deleted_space', pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_space_by_booking(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        specific_space = SpecificSpaceByBooking()

        specific_space.input(db_protocol_rollback)
        assert not specific_space.is_active()

        extracted_account_id_protocol = ExtractedAccountIdProtocol(
            account_id=0
        )
        specific_space.input(extracted_account_id_protocol)
        assert not specific_space.is_active()

        booking = await self._get_booking(conn)
        booking_protocol = BookingProtocol(
            booking=BookingModel(**booking) if booking else None
        )
        specific_space.input(booking_protocol)
        assert specific_space.is_active()

        if test_case == 'deleted_space':
            await conn.execute(
                """
                update  "space" s
                set     is_deleted = true
                from    booking b
                where   s.space_id = b.space_id
                and     b.booking_id = $1;
                """,
                booking['booking_id'],
            )

        with expected_error:
            result = await specific_space.output()

            assert isinstance(result, SpaceProtocol)
            assert result.space


@pytest.mark.asyncio
class TestSpecificCalendarSpace:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_space_id', not_raises(Exception)),
            ('invalid_space_id', pytest.raises(NotFoundError)),
            ('deleted_space', pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_calendar_space(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificCalendarSpace()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        store.input(ExtractedAccountIdProtocol(account_id=0))
        assert not store.is_active()

        space_id = (
            await conn.fetchval(
                """
                select space_id from "space" order by random() limit 1;
                """
            )
            if test_case in ('valid_space_id', 'deleted_space')
            else 999999
        )
        extracted_calendar_request_fields_protocol = (
            ExtractedCalendarRequestFieldsProtocol(
                calendar_request_fields=CalendarRequestFields(
                    auth_code=None,
                    space_id=space_id,
                    redirect_url='https://dev.asq.global',
                )
            )
        )
        store.input(extracted_calendar_request_fields_protocol)
        assert store.is_active()

        if test_case == 'deleted_space':
            await conn.execute(
                """
                update  "space" s
                set     is_deleted = true
                where   s.space_id = $1;
                """,
                space_id,
            )

        with expected_error:
            result = await store.output()
            assert isinstance(result, SpaceProtocol)
            assert result.space


class CreatedSpaceTestCase(enum.Enum):
    VALID_ID = enum.auto()
    INVALID_ID = enum.auto()
    NO_PREPARATION_TIME_SPECIFIED = enum.auto()
    NO_CLEANING_TIME_SPECIFIED = enum.auto()
    AFTERPAY_ALLOWED = enum.auto()


@pytest.mark.asyncio
class TestCreatedSpace:
    @staticmethod
    def _get_extracted_space_fields(venue_id, test_case):
        fields = RAW_SPACE_DATA.copy()
        fields['venue_id'] = venue_id

        if test_case == CreatedSpaceTestCase.NO_PREPARATION_TIME_SPECIFIED:
            fields.pop('preparation_time', None)
        elif test_case == CreatedSpaceTestCase.NO_CLEANING_TIME_SPECIFIED:
            fields.pop('service_break', None)
        elif test_case == CreatedSpaceTestCase.AFTERPAY_ALLOWED:
            fields['is_afterpay_allowed'] = True
        return ExtractedSpaceFieldsProtocol(
            space_fields=SpaceInputModel(**fields)
        )

    @staticmethod
    async def _get_venue_id_protocol(conn, test_case):
        if test_case == CreatedSpaceTestCase.INVALID_ID:
            return ExtractedVenueIdProtocol(venue_id=999999)

        venue_id = await conn.fetchval(
            """
            select venue_id from venue order by random() limit 1;
            """
        )
        assert venue_id
        return ExtractedVenueIdProtocol(venue_id=venue_id)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (CreatedSpaceTestCase.VALID_ID, not_raises(Exception)),
            (CreatedSpaceTestCase.INVALID_ID, pytest.raises(NotFoundError)),
            (
                CreatedSpaceTestCase.NO_PREPARATION_TIME_SPECIFIED,
                not_raises(Exception),
            ),
            (
                CreatedSpaceTestCase.NO_CLEANING_TIME_SPECIFIED,
                not_raises(Exception),
            ),
            (
                CreatedSpaceTestCase.AFTERPAY_ALLOWED,
                not_raises(Exception),
            ),
        ],
    )
    async def test_created_space(
        self,
        db_protocol_rollback,
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = CreatedSpace()

        venue_id_protocol = await self._get_venue_id_protocol(conn, test_case)
        store.input(venue_id_protocol)
        assert not store.is_active()

        venue_id = venue_id_protocol.venue_id
        space_fields_protocol = self._get_extracted_space_fields(
            venue_id, test_case
        )
        store.input(space_fields_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, SpaceProtocol)
            assert result.space.space_id

            # check if space name and reference were generated correctly
            space_name = result.space.space_name
            space_reference = result.space.space_reference

            assert space_reference == space_name.split('#')[1]
            assert not result.space.space_availability

            # newly created spaces must be inactive (unpublished)
            space_id = result.space.space_id
            assert not result.space.is_active

            assert not await conn.fetchval(
                """
                select is_active from "space" where space_id = $1;
                """,
                space_id,
            )

            # check the preparation and service break time has a fallback default value if not provided
            if test_case == CreatedSpaceTestCase.NO_PREPARATION_TIME_SPECIFIED:
                assert result.space.preparation_time == 0
                assert result.space.service_break > 0
            elif test_case == CreatedSpaceTestCase.NO_CLEANING_TIME_SPECIFIED:
                assert result.space.preparation_time > 0
                assert result.space.service_break == 0
            else:
                assert result.space.preparation_time > 0
                assert result.space.service_break > 0

            assert result.space.is_afterpay_allowed == (
                test_case == CreatedSpaceTestCase.AFTERPAY_ALLOWED
            )

            # check SEO details created by triggers
            assert await conn.fetch(
                """
                select 1 from space_seo where space_id = $1;
                """,
                space_id,
            )
            assert await conn.fetch(
                """
                select 1 from space_seo_extra where space_id = $1;
                """,
                space_id,
            )
            assert await conn.fetch(
                """
                select 1 from space_faq where space_id = $1;
                """,
                space_id,
            )


@pytest.mark.asyncio
class TestUpdatedSpace:
    _space_internal_name: str = 'New internal name'

    @staticmethod
    async def _get_account(conn, test_case):
        if test_case == 'user_not_vendor':
            account = await conn.fetchrow(
                """
                with selected_account as (
                    select      a.*
                    ,           r.role_type
                    ,           aor.organisation_id
                    from        account a
                    inner join  account_organisation_role aor
                            on  a.account_id = aor.account_id
                    inner join  "role" r
                            on  aor.role_id = r.role_id
                    where       r.role_type = 'OWNER'
                    limit       1
                ),
                updated_aor as (
                    update account_organisation_role aor
                    set role_id = (select role_id from role where role_type = 'VENUE_MANAGER'::roletype)
                    where aor.organisation_id = (select organisation_id from selected_account)
                    returning *
                )
                select      a.*
                from        account a
                inner join  updated_aor aor
                        on  a.account_id = aor.account_id
                inner join  "role" r
                        on  aor.role_id = r.role_id
                where       r.role_type = 'VENUE_MANAGER'::roletype;
                """,
            )
        else:
            account = await conn.fetchrow(
                """
                    select      a.*
                    ,           r.role_type
                    ,           aor.organisation_id
                    from        account a
                    inner join  account_organisation_role aor
                            on  a.account_id = aor.account_id
                    inner join  "role" r
                            on  aor.role_id = r.role_id
                    where       r.role_type = 'OWNER'
                    limit       1
                """
            )
        assert account
        return AccountModel(**account)

    def _get_extracted_space_update_fields_protocol(self, test_case):
        fields = {
            'internal_name': self._space_internal_name,
            'short_day_price': 9.0,
            'is_active': True,
            'book_before_min_th': 0,
        }

        if test_case == 'space_can_be_set_for_afterpay':
            fields['is_afterpay_allowed'] = True

        return ExtractedSpaceUpdateFieldsProtocol(
            space_fields=SpaceUpdateInputModel(**fields)
        )

    @staticmethod
    async def _get_extracted_space_id_protocol(conn, test_case):
        if test_case == 'invalid_space_id':
            space_id = 999999
        else:
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    organisation_reliability_rating orr on o.organisation_id = orr.organisation_id
                where   s.is_afterpay_allowed is false
                and     orr.score > 0
                order   by random()
                limit   1;
                """
            )
            assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @staticmethod
    async def _get_organisation_rating_protocol(conn, space_id):
        rating = await conn.fetchrow(
            """
            select  orr.*
            from    organisation_reliability_rating orr
            join    organisation o on orr.organisation_id = o.organisation_id
            left join venue v on o.organisation_id = v.organisation_id
            left join "space" s on v.venue_id = s.venue_id
            where   s.space_id = $1
            """,
            space_id,
        )
        return OrganisationRatingProtocol(
            rating=OrganisationRatingModel(**rating) if rating else None
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('space_can_be_updated', not_raises(NotFoundError)),
            ('space_can_be_set_for_afterpay', not_raises(NotFoundError)),
            ('invalid_space_id', pytest.raises(NotFoundError)),
            ('user_not_vendor', pytest.raises(ApiAccessError)),
            (
                'can_not_be_activated_when_organisation_rating_is_0',
                pytest.raises(ApiAccessError),
            ),
        ],
    )
    async def test_updated_space(
        self,
        db_protocol_rollback,  # conftest fixture
        expected_error,
        test_case,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn, test_case)

        store = UpdatedSpace(request=req)

        extracted_space_update_fields_protocol = (
            self._get_extracted_space_update_fields_protocol(test_case)
        )
        store.input(extracted_space_update_fields_protocol)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn, test_case)
        )
        space_id = extracted_space_id_protocol.space_id
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        organisation_rating_protocol = (
            await self._get_organisation_rating_protocol(conn, space_id)
        )
        if test_case == 'can_not_be_activated_when_organisation_rating_is_0':
            organisation_rating_protocol.rating.score = 0
        store.input(organisation_rating_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, SpaceProtocol)
            assert result.space
            assert result.space.space_id
            assert result.space.internal_name == self._space_internal_name
            assert result.space.short_day_price == 9.0
            assert result.space.is_afterpay_allowed == (
                test_case == 'space_can_be_set_for_afterpay'
            )

            # https://asq.atlassian.net/browse/WM-3602
            # check the space SEO h1 got updated after space name update
            space_seo_h1 = await conn.fetchval(
                """
                select h1 from space_seo where space_id = $1;
                """,
                result.space.space_id,
            )
            assert self._space_internal_name in space_seo_h1


@pytest.mark.asyncio
class TestDeletedSpace:
    @staticmethod
    async def _get_account(conn, test_case):
        if test_case in (
            'space_can_be_deleted',
            'invalid_space_id',
            'space_can_not_be_deleted',
        ):
            account = await conn.fetchrow(
                """
                select  a.*
                ,       r.role_type
                ,       aor.organisation_id
                from    account a
                join    account_organisation_role aor on  a.account_id = aor.account_id
                join    "role" r on  aor.role_id = r.role_id
                where   r.role_type = 'OWNER'
                limit   1;
                """
            )
        else:
            account = await conn.fetchrow(
                """
                with selected_account as (
                    select      a.*
                    ,           r.role_type
                    ,           aor.organisation_id
                    from        account a
                    inner join  account_organisation_role aor
                            on  a.account_id = aor.account_id
                    inner join  "role" r
                            on  aor.role_id = r.role_id
                    where       r.role_type = 'OWNER'
                    limit       1
                ),
                updated_aor as (
                    update account_organisation_role aor
                    set role_id = (select role_id from role where role_type = 'VENUE_MANAGER'::roletype)
                    where aor.organisation_id = (select organisation_id from selected_account)
                    returning *
                )
                select      a.*
                from        account a
                inner join  updated_aor aor
                        on  a.account_id = aor.account_id
                inner join  "role" r
                        on  aor.role_id = r.role_id
                where       r.role_type = 'VENUE_MANAGER'::roletype;
                """,
            )
        assert account
        return AccountModel(**account)

    @staticmethod
    async def _get_space_id(conn):
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            where   s.is_active is true
            order   by random()
            limit   1;
            """
        )
        assert space_id
        return space_id

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('space_can_be_deleted', not_raises(Exception)),
            ('invalid_space_id', pytest.raises(NotFoundError)),
            ('user_not_vendor', pytest.raises(ApiAccessError)),
            ('space_can_not_be_deleted', pytest.raises(ApiAccessError)),
        ],
    )
    async def test_deleted_space(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn, test_case)

        store = DeletedSpace(request=req)

        space_id = (
            999999
            if test_case == 'invalid_space_id'
            else await self._get_space_id(conn)
        )

        if test_case == 'space_can_be_deleted':
            # insert space notification and action card
            await conn.execute(
                """
                insert into event_notification(
                    account_id, venue_id, space_id, organisation_id, event_type, event_status, event_name
                )
                values(
                    (select account_id from account where account_state = 'BOOKER'::accountstates limit 1),
                    (select venue_id from "space" where space_id = $1),
                    $1,
                    (
                        select  organisation_id
                        from    venue
                        where   venue_id = (select venue_id from "space" where space_id = $1)
                    ),
                    'NOTIFICATION'::eventtypes,
                    'EXPIRED'::eventstatuses,
                    'booking_passed'
                ),
                (
                    (select account_id from account where account_state = 'VENDOR'::accountstates limit 1),
                    (select venue_id from "space" where space_id = $1),
                    $1,
                    (
                        select  organisation_id
                        from    venue
                        where   venue_id = (select venue_id from "space" where space_id = $1)
                    ),
                    'ACTION'::eventtypes,
                    'ACTIVE'::eventstatuses,
                    'space_activated'
                );
                """,
                space_id,
            )

        store.input(ExtractedSpaceIdProtocol(space_id=space_id))
        assert not store.is_active()

        allowed_deleted_space_protocol = AllowedDeletedSpaceProtocol(
            is_allowed=test_case
            in ('space_can_be_deleted', 'invalid_space_id', 'user_not_vendor')
        )
        store.input(allowed_deleted_space_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, SpaceProtocol)
            assert result.space
            assert not result.space.is_active
            assert await conn.fetchval(
                """
                select  is_deleted
                from    "space" s
                where   s.space_id = $1;
                """,
                result.space.space_id,
            )

            # check if space notifications are deleted
            assert not await conn.fetch(
                """
                select 1 from event_notification where space_id = $1 and is_deleted is false;
                """,
                result.space.space_id,
            )


@pytest.mark.asyncio
class TestFavoredSpace:
    @staticmethod
    async def _get_account_with_favorites(conn, is_already_favorite):
        if is_already_favorite:
            account = await conn.fetchrow(
                """
                with selected_random_account as (
                    select account_id from account where account_state = 'BOOKER'::accountstates limit 1
                )
                insert into rel_account_favorite_space(account_id, space_id)
                values (
                    (select account_id from selected_random_account),
                    (select space_id from "space" order by random() limit 1)
                )
                returning account_id, space_id;
                """
            )
        else:
            account = await conn.fetchrow(
                """
                select  a.account_id, s.space_id
                from    account a
                left join rel_account_favorite_space fs on a.account_id = fs.account_id
                join lateral (
                    select  s1.space_id
                    from    "space" s1
                    left join rel_account_favorite_space fs on s1.space_id = fs.space_id
                    where   fs.space_id is null
                    order by random()
                    limit   1
                ) s on true
                where   fs.account_id is null;
                """
            )
        assert account
        return account

    @pytest.mark.parametrize(
        'has_valid_id,is_already_favorite,expected_error',
        [
            # Space has valid ID and not in favorites
            (True, False, not_raises(Exception)),
            # Space has valid ID and in favorites
            (True, True, pytest.raises(ConflictStateError)),
            # Has invalid ID
            (False, False, pytest.raises(NotFoundError)),
        ],
    )
    async def test_favored_space(
        self,
        db_protocol_rollback,
        has_valid_id,
        expected_error,
        is_already_favorite,
    ):
        conn = db_protocol_rollback.connection

        store = FavoredSpace()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        account_with_favorites = await self._get_account_with_favorites(
            conn, is_already_favorite
        )
        account_id = account_with_favorites.get('account_id')
        space_id = account_with_favorites.get('space_id')
        store.input(ExtractedAccountIdProtocol(account_id=account_id))
        assert not store.is_active()

        store.input(
            ExtractedSpaceIdProtocol(
                space_id=space_id if has_valid_id else 999999
            )
        )
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, FavoredSpaceProtocol)
            assert result.account_id == account_id
            assert result.space_id == space_id


@pytest.mark.asyncio
class TestRemovedFavoriteSpace:
    @staticmethod
    async def _get_account_with_favorites(conn):
        # get random account without favorite spaces
        account = await conn.fetchrow(
            """
            select  a.account_id
            from    account a
            left join rel_account_favorite_space fs on a.account_id = fs.account_id
            where   a.account_state = 'BOOKER'::accountstates
            and     fs.account_id is null
            limit   1
            """
        )
        assert account

        # get random space ID
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            left join rel_account_favorite_space fs on s.space_id = fs.space_id
            where   fs.space_id is null
            order by random()
            limit   1;
            """
        )
        assert space_id

        # add favorite space for the account
        await conn.execute(
            """
            insert into rel_account_favorite_space(account_id, space_id)
            select  $1, $2;
            """,
            account['account_id'],
            space_id,
        )
        return account, space_id

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('space_is_in_favorites', not_raises(Exception)),
            ('space_is_not_in_favorites', pytest.raises(ConflictStateError)),
            ('invalid_space_id', pytest.raises(ConflictStateError)),
        ],
    )
    async def test_removed_favorite_space(
        self, db_protocol_rollback, test_case, expected_error
    ):
        conn = db_protocol_rollback.connection

        store = RemovedFavoriteSpace()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        account, space_id = await self._get_account_with_favorites(conn)
        account_id = account.get('account_id')

        store.input(ExtractedAccountIdProtocol(account_id=account_id))
        assert not store.is_active()

        if test_case == 'invalid_space_id':
            space_id = 999999
        elif test_case == 'space_is_not_in_favorites':
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                left join rel_account_favorite_space fs on s.space_id = fs.space_id
                where   fs.space_id is null
                limit   1;
                """
            )

        store.input(ExtractedSpaceIdProtocol(space_id=space_id))

        with expected_error:
            result = await store.output()

            assert isinstance(result, GraphOutroProtocol)
            assert result.response == {'result': 'OK'}


@pytest.mark.asyncio
class TestCustomerFavoriteSpaces:
    @staticmethod
    async def _get_account_id_protocol(conn, test_case):
        if test_case in ('has_favorites', 'has_favorites_but_deleted'):
            # add favorites to a random account
            account = await conn.fetchrow(
                """
                with selected_random_account as (
                    select account_id from account where account_state = 'BOOKER'::accountstates limit 1
                )
                insert into rel_account_favorite_space(account_id, space_id)
                values (
                    (select account_id from selected_random_account),
                    (select space_id from "space" where is_active is true order by random() limit 1)
                )
                returning account_id, space_id;
                """
            )
            assert account
            account_id = account.get('account_id')
            space_id = account.get('space_id')

            if test_case == 'has_favorites_but_deleted':
                await conn.execute(
                    """
                    update  "space" s
                    set     is_deleted = true
                    where   s.space_id = $1;
                    """,
                    space_id,
                )
        else:
            account_id = await conn.fetchval(
                """
                select  a.account_id
                from    account as a
                left join rel_account_favorite_space as fs on fs.account_id = a.account_id
                where   fs.account_id is null
                order by random()
                limit   1;
                """
            )
        assert account_id
        return ExtractedAccountIdProtocol(account_id=account_id)

    @staticmethod
    def _get_extracted_pagination_protocol():
        return ExtractedPaginationProtocol(
            PaginationModel(
                is_enabled=True,
                page=1,
                size=10,
            )
        )

    @pytest.mark.parametrize(
        'test_case',
        ['has_favorites', 'has_no_favorites', 'has_favorites_but_deleted'],
    )
    async def test_customer_favorite_spaces(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        # clean favorites table
        await truncate_table(conn, 'rel_account_favorite_space')

        store = CustomerFavoriteSpaces()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        account_id_protocol = await self._get_account_id_protocol(
            conn, test_case
        )
        store.input(account_id_protocol)
        assert not store.is_active()

        extracted_pagination_protocol = (
            self._get_extracted_pagination_protocol()
        )
        store.input(extracted_pagination_protocol)

        result = await store.output()
        assert isinstance(result, SpacesProtocol)

        assert bool(result.spaces) == (test_case == 'has_favorites')
        spaces = result.spaces
        assert isinstance(spaces, list)

        if test_case == 'has_favorites':
            assert all(isinstance(space, SpaceModel) for space in spaces)


# https://asq.atlassian.net/browse/WM-1992
@pytest.mark.asyncio
class TestCancellationThresholdIsNotModified:
    @staticmethod
    async def _get_space_owner(conn, space_id):
        owner = await conn.fetchrow(
            """
            select  a.*
            ,       r.role_type
            ,       o.organisation_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    role r on aor.role_id = r.role_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    venue v on o.organisation_id = v.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            where   s.space_id = $1
            and     r.role_type = 'OWNER'::roletype;
            """,
            space_id,
        )
        assert owner
        return AccountModel(**owner)

    async def test_space_cancellation_th_is_not_modified_after_activation(
        self, db_protocol_rollback
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        # get random space ID
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    account a on aor.account_id = a.account_id
            where   r.role_type = 'OWNER'::roletype
            order   by random()
            limit   1;
            """
        )
        assert space_id

        req['account'] = await self._get_space_owner(conn, space_id)

        # set space cancellation threshold to 1 hour
        cancellation_th = await conn.fetchval(
            """
            update  "space" s
            set     cancellation_th = 1
            where   s.space_id = $1
            returning s.cancellation_th;
            """,
            space_id,
        )
        assert cancellation_th == 1

        # deactivate the space
        await conn.execute(
            """
            update  "space" s
            set     is_active = false
            where   s.space_id = $1;
            """,
            space_id,
        )

        # activate the space using the full flow
        store = UpdatedSpace(request=req)
        store.input(db_protocol_rollback)
        assert not store.is_active()

        organisation_rating_protocol = OrganisationRatingProtocol(rating=None)
        store.input(organisation_rating_protocol)
        assert not store.is_active()

        extracted_space_update_fields_protocol = (
            ExtractedSpaceUpdateFieldsProtocol(
                space_fields=SpaceUpdateInputModel(is_active=True)
            )
        )
        store.input(extracted_space_update_fields_protocol)
        assert not store.is_active()

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert result.space.cancellation_th == cancellation_th


class SpacesBySlugTestCase(enum.Enum):
    ALL_SLUGS_VALID = enum.auto()
    ONE_SLUG_IS_INVALID = enum.auto()
    NO_SLUGS = enum.auto()


@pytest.mark.asyncio
class TestSpacesBySlug:
    @staticmethod
    async def _get_space_and_owner(conn, test_case):
        account_id = 0
        space_id = 999999

        if test_case in (
            SpecificSpaceTestCase.VALID_SPACE_AND_USER_IS_NOT_OWNER,
            SpecificSpaceTestCase.VALID_SPACE_AND_USER_IS_VENDOR,
            SpecificSpaceTestCase.VALID_SPACE_AND_USER_IS_MANAGER,
        ):
            space_with_owner = await conn.fetchrow(
                """
                select  s.space_id, a.account_id, o.organisation_id
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                join    image i on a.account_id = i.entity_id and i.entity_type = 'ACCOUNT'::imageentitytypes
                order by random()
                limit 1;
                """
            )
            assert space_with_owner
            space_id = space_with_owner['space_id']

            if (
                test_case
                == SpecificSpaceTestCase.VALID_SPACE_AND_USER_IS_VENDOR
            ):
                account_id = space_with_owner['account_id']
            if (
                test_case
                == SpecificSpaceTestCase.VALID_SPACE_AND_USER_IS_MANAGER
            ):
                account_id = await conn.fetchval(
                    """
                    insert into account_organisation_role(account_id, organisation_id, role_id)
                    values(
                        (
                            select  a.account_id
                            from    account a
                            left join account_organisation_role aor on a.account_id = aor.account_id
                            where   aor.account_id is null
                            order by random()
                            limit   1
                        ),
                        $1,
                        (select role_id from "role" where role_type = 'VENUE_MANAGER'::roletype)
                    )
                    returning account_id;
                    """,
                    space_with_owner['organisation_id'],
                )
        return space_id, account_id

    @pytest.mark.parametrize(
        'test_case',
        [
            SpacesBySlugTestCase.ALL_SLUGS_VALID,
            SpacesBySlugTestCase.ONE_SLUG_IS_INVALID,
            SpacesBySlugTestCase.NO_SLUGS,
        ],
    )
    async def test_spaces_by_slug(self, db_protocol_rollback, test_case):
        conn = db_protocol_rollback.connection

        store = SpacesBySlug()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        valid_space_slugs = await conn.fetch(
            """
            select  s.space_url, s.space_id
            from    "space" s
            order by random()
            limit   5;
            """
        )
        assert len(valid_space_slugs) == 5
        space_slugs = [space['space_url'] for space in valid_space_slugs]

        if test_case == SpacesBySlugTestCase.ONE_SLUG_IS_INVALID:
            space_slugs[0] = '/dzIyhity/nh-conference-centre-leeuwenhors/999'
        elif test_case == SpacesBySlugTestCase.NO_SLUGS:
            space_slugs = []

        extracted_space_slugs_protocol = ExtractedSpaceSlugsProtocol(
            space_slugs=space_slugs
        )
        store.input(extracted_space_slugs_protocol)
        assert store.is_active()

        result = await store.output()

        assert isinstance(result, SpacesProtocol)

        # verify if the returned number of spaces is correct
        returned_space_ids = {space.space_id for space in result.spaces}
        assert (
            len(returned_space_ids) == 5
            if test_case == SpacesBySlugTestCase.ALL_SLUGS_VALID
            else 4
        )


@pytest.mark.asyncio
class TestSpacesById:
    @staticmethod
    async def _get_extracted_space_ids_protocol(conn, test_case):
        space_ids = (
            await conn.fetch(
                """
                select  s.space_id
                from    "space" s
                order by random()
                limit   $1;
                """,
                test_case,
            )
            if test_case
            else []
        )
        return ExtractedSpaceIdsProtocol(
            space_ids=[space['space_id'] for space in space_ids]
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            # One space
            (1, not_raises(Exception)),
            # Two spaces
            (2, not_raises(Exception)),
            # No spaces
            (0, not_raises(Exception)),
        ],
    )
    async def test_spaces_by_id(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = SpacesById()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_space_ids_protocol = (
            await self._get_extracted_space_ids_protocol(conn, test_case)
        )
        store.input(extracted_space_ids_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, SpacesProtocol)
            assert len(result.spaces) == test_case


@pytest.mark.asyncio
class TestAllActiveSpaces:
    async def test_all_active_spaces(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        store = AllActiveSpaces(include_highlighted=False)

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpacesProtocol)
        assert result.spaces

        for space in result.spaces:
            assert space.min_guests == await conn.fetchval(
                """
                select  min(sc.min_guests)
                from    space_configuration sc
                where   sc.space_id = $1;
                """,
                space.space_id,
            )
            assert space.max_guests == await conn.fetchval(
                """
                select  max(sc.max_guests)
                from    space_configuration sc
                where   sc.space_id = $1;
                """,
                space.space_id,
            )


@pytest.mark.asyncio
class TestSpecificSpaceSeo:
    @staticmethod
    async def _get_extracted_space_id_protocol(conn):
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    space_seo ss on ss.space_id = s.space_id
            order   by random()
            limit   1;
            """
        )
        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'seo_for_nl_locale',
            'seo_for_en_locale',
        ],
    )
    async def test_specific_space_seo(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificSpaceSeo()
        default_locale = LocaleType.NL

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if test_case == 'seo_for_en_locale':
            default_locale = LocaleType.EN

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=default_locale
        )
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn)
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpaceSeoProtocol)
        assert result.seo
        assert result.seo.h1 == await conn.fetchval(
            """
            select  ss.h1
            from    space_seo ss
            where   ss.space_id = $1
            and     ss.language = $2;
            """,
            result.seo.space_id,
            default_locale.value.lower(),
        )


@pytest.mark.asyncio
class TestSpecificSpaceSeoExtra:
    @staticmethod
    async def _get_extracted_space_id_protocol(test_case, conn):
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    space_seo_extra sse on sse.space_id = s.space_id
            order   by random()
            limit   1;
            """
        )
        assert space_id

        if test_case == 'no_seo_extra':
            await conn.execute(
                """
                delete from space_seo_extra where space_id = $1;
                """,
                space_id,
            )
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'seo_extra_for_nl_locale',
            'seo_extra_for_en_locale',
            'no_seo_extra',
        ],
    )
    async def test_specific_space_seo_extra(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificSpaceSeoExtra()
        default_locale = LocaleType.NL

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if test_case == 'seo_extra_for_en_locale':
            default_locale = LocaleType.EN

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=default_locale
        )
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(test_case, conn)
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpaceSeoExtraProtocol)
        assert bool(result.seo_extra) == (test_case != 'no_seo_extra')


@pytest.mark.asyncio
class TestSpecificSpaceFaqs:
    @staticmethod
    async def _get_extracted_space_id_protocol(test_case, conn):
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    space_faq sf on sf.space_id = s.space_id
            order   by random()
            limit   1;
            """
        )
        assert space_id

        if test_case == 'no_faqs':
            await conn.execute(
                """
                delete from space_faq where space_id = $1;
                """,
                space_id,
            )
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'faqs_for_nl_locale',
            'faqs_for_en_locale',
            'no_faqs',
        ],
    )
    async def test_specific_space_faqs(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificSpaceFaqs()
        default_locale = LocaleType.NL

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if test_case == 'faqs_for_en_locale':
            default_locale = LocaleType.EN

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=default_locale
        )
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(test_case, conn)
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpaceFaqsProtocol)
        assert bool(result.faqs) == (test_case != 'no_faqs')


@pytest.mark.asyncio
class TestUpdatedSpaceSeo:
    _new_h1: str = 'new h1'
    _new_h2: str = 'new h2'
    _new_seo_description: str = 'new seo description'

    async def _get_extracted_space_seo_protocol(self, conn, test_case):
        space = await conn.fetchrow(
            """
            select  s.*
            from    "space" s
            order   by random()
            limit   1;
            """
        )
        assert space

        space_seo_details = {
            'space_id': space['space_id'],
            'h1': self._new_h1 if test_case != 'h1_is_missing' else None,
            'h2': self._new_h2 if test_case != 'h2_is_missing' else None,
            'description': self._new_seo_description
            if test_case != 'seo_description_is_missing'
            else None,
        }

        return ExtractedSpaceSeoProtocol(
            seo=SpaceSeoInputModel(**space_seo_details)
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'happy_path_user_locale_nl',
            'happy_path_user_locale_en',
            'h1_is_missing',
            'h2_is_missing',
            'seo_description_is_missing',
        ],
    )
    async def test_updated_space_seo(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        store = UpdatedSpaceSeo()
        default_locale = LocaleType.NL

        if test_case == 'happy_path_user_locale_en':
            default_locale = LocaleType.EN

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=default_locale
        )
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        extracted_space_seo_protocol = (
            await self._get_extracted_space_seo_protocol(conn, test_case)
        )
        store.input(extracted_space_seo_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpaceSeoProtocol)

        if test_case == 'h2_is_missing':
            assert result.seo.h2 is not None and result.seo.h2 != self._new_h2
        else:
            assert result.seo.h2 == self._new_h2

        if test_case == 'h1_is_missing':
            assert result.seo.h1 is not None and result.seo.h1 != self._new_h1
        else:
            assert result.seo.h1 == self._new_h1

        if test_case == 'seo_description_is_missing':
            assert (
                result.seo.description is not None
                and result.seo.description != self._new_seo_description
            )
        else:
            assert result.seo.description == self._new_seo_description

        assert (
            result.seo.language == LocaleType.NL
            if test_case != 'happy_path_user_locale_en'
            else LocaleType.EN
        )
