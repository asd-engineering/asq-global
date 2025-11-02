"""
backend.tests.venue.test_stores
"""

import pytest

from aiohttp.test_utils import make_mocked_request

from backend.apps.account.models import AccountModel
from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionIdProtocol,
)
from backend.apps.geo.models import GeoModel
from backend.apps.geo.stores.protocols import SavedPlaceProtocol
from backend.apps.role.models import RoleModel
from backend.apps.role.stores.protocols import RoleProtocol
from backend.apps.slug.validators.protocols import SlugLevelsProtocol
from backend.apps.venue.extractors.protocols import (
    ExtractedVenueIdProtocol,
    ExtractedVenueUpdatingFieldsProtocol,
    ExtractedVenueCreationFieldsProtocol,
)
from backend.apps.venue.stores.all_venues import (
    AllAccountVenues,
    AllCollectionVenues,
)
from backend.apps.venue.stores.protocols import VenuesProtocol
from backend.apps.venue.stores.created_venue import CreatedVenue
from backend.apps.venue.stores.deleted_venue import DeletedVenue
from backend.apps.venue.stores.specific_venue import SpecificVenueById
from backend.apps.venue.stores.specific_venue import SpecificVenueBySlug
from backend.apps.venue.stores.protocols import VenueProtocol
from backend.apps.venue.stores.updated_venue import UpdatedVenue
from backend.apps.venue.types import VenueType
from backend.apps.venue.validators.models import (
    VenueInputModel,
    VenueUpdateInputModel,
)
from backend.apps.venue.validators.protocols import AllowedDeletedVenueProtocol
from backend.tests.conftest import not_raises
from backend.utils.exceptions import ApiAccessError
from backend.utils.exceptions import NotFoundError


VENUE_JSON_DATA = {
    'venue_name': 'Huge palace with stuuning view at sightseeing location',
    'venue_description': 'Description for new Venue',
    'place_id': 'ChIJwwlNLKapyEcRYc1nvZUEMh4',
    'working_time': [
        {'week_day': 1, 'open_time': 540, 'close_time': 1290},
        {'week_day': 2, 'open_time': 570, 'close_time': 1260},
    ],
    'contact_name': 'Contact_name_here',
    'contact_phone': '+380 97 402 75 36',
    'contact_email': 'email@none.none.net',
    'allow_customer_catering': False,
    'label_id': 1,
    'venue_type': VenueType.BUSINESS.value,
}


@pytest.mark.asyncio
class TestSpecificVenueBySlug:
    @staticmethod
    async def _get_specific_slug_levels_protocol(conn, test_case):
        if test_case == 'invalid_venue_slug':
            return SlugLevelsProtocol(slug={'slug': '/yutgh657/random/'})

        venue = await conn.fetchrow(
            """
            select  v.venue_hash, v.venue_slug
            from    venue v
            join    working_time wt on v.venue_id = wt.venue_id
            join    image i on i.entity_id = v.venue_id and i.entity_type = 'VENUE'::imageentitytypes
            where   wt.open_time between 0 and 1439
            and     wt.close_time between 0 and 1439
            and     wt.close_time > wt.open_time
            order   by random()
            limit   1;
            """
        )
        assert venue
        venue_hash = venue['venue_hash']
        venue_slug = venue['venue_slug']

        if test_case == 'deleted_venue':
            await conn.execute(
                """
                update  venue v
                set     is_deleted = true
                where   v.venue_hash = $1;
                """,
                venue_hash,
            )
        return SlugLevelsProtocol(
            slug={'slug': f'/{venue_hash}/{venue_slug}/'}
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_venue_slug', not_raises(Exception)),
            ('invalid_venue_slug', pytest.raises(NotFoundError)),
            ('deleted_venue', not_raises(Exception)),
        ],
    )
    async def test_specific_venue_by_slug(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        specific_venue = SpecificVenueBySlug()

        specific_venue.input(db_protocol_rollback)
        assert not specific_venue.is_active()

        slugs_protocol = await self._get_specific_slug_levels_protocol(
            conn, test_case
        )
        specific_venue.input(slugs_protocol)
        assert specific_venue.is_active()

        with expected_error:
            result = await specific_venue.output()

            assert isinstance(result, VenueProtocol)
            assert result.venue
            assert result.venue.venue_type
            assert result.venue.venue_images


@pytest.mark.asyncio
class TestSpecificVenueById:
    @staticmethod
    async def _get_extracted_venue_id_protocol(conn, test_case):
        if test_case == 'invalid_venue_id':
            venue_id = 999999
        else:
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                join    working_time wt on v.venue_id = wt.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                join    image i on a.account_id = i.entity_id and i.entity_type = 'ACCOUNT'::imageentitytypes
                join    image vi on vi.entity_id = v.venue_id and vi.entity_type = 'VENUE'::imageentitytypes
                where   wt.open_time between 0 and 1439
                and     wt.close_time between 0 and 1439
                and     wt.close_time > wt.open_time
                order   by random()
                limit   1;
                """
            )

            await conn.execute(
                """
                update  venue v
                set     venue_meta_title = 'Meta title'
                ,       venue_meta_description = 'Meta description'
                where   v.venue_id = $1;
                """,
                venue_id,
            )

            if test_case == 'deleted_venue':
                await conn.execute(
                    """
                    update  venue v
                    set     is_deleted = true
                    where   v.venue_id = $1;
                    """,
                    venue_id,
                )
        assert venue_id
        return ExtractedVenueIdProtocol(venue_id=venue_id)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_venue_id', not_raises(Exception)),
            ('invalid_venue_id', pytest.raises(NotFoundError)),
            ('deleted_venue', pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_venue_by_id(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificVenueById()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_venue_id_protocol = (
            await self._get_extracted_venue_id_protocol(conn, test_case)
        )
        store.input(extracted_venue_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, VenueProtocol)
            assert result.venue
            assert result.venue.venue_meta_title
            assert result.venue.venue_meta_description
            assert result.venue.venue_type
            assert result.venue.venue_images

            # check there is a vendor's avatar link in the response
            assert result.venue.host_avatar_link


@pytest.mark.asyncio
class TestAllAccountVenues:
    @staticmethod
    async def _get_account(conn, test_case):
        if test_case in ('vendor_with_venues', 'deleted_venues'):
            account = await conn.fetchrow(
                """
                select      a.*, r.role_type, aor.organisation_id
                from        account a
                join        account_organisation_role aor on a.account_id = aor.account_id
                join        "role" r on aor.role_id = r.role_id
                join        venue v on v.organisation_id = aor.organisation_id
                join        working_time wt on v.venue_id = wt.venue_id
                join        image i on v.venue_id = i.entity_id and i.entity_type = 'VENUE'::imageentitytypes
                where       wt.open_time < 1439
                and         wt.close_time < 1439
                and         wt.close_time > wt.open_time
                order       by random()
                limit       1;
                """
            )
        else:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                order by random()
                limit   1;
                """
            )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'test_case',
        [
            'vendor_with_venues',
            'not_a_vendor',
            'deleted_venues',
        ],
    )
    async def test_all_account_venues(
        self,
        db_protocol_rollback,  # conftest fixtures
        test_case,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('GET', '/')
        req['account'] = await self._get_account(conn, test_case)

        store = AllAccountVenues(request=req)

        store.input(db_protocol_rollback)
        assert store.is_active()

        if test_case == 'deleted_venues':
            await conn.execute(
                """
                update  venue v
                set     is_deleted = true
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    venue v2 on o.organisation_id = v2.organisation_id
                where   v.venue_id = v2.venue_id
                and     a.account_id = $1;
                """,
                req['account'].account_id,
            )

        result = await store.output()
        assert isinstance(result, VenuesProtocol)
        assert bool(result.venues) == (test_case == 'vendor_with_venues')

        if test_case == 'vendor_with_venues':
            assert result.venues[0].venue_type
            assert result.venues[0].venue_images


@pytest.mark.asyncio
class TestAllCollectionVenues:
    @staticmethod
    async def _get_extracted_collection_id_protocol(conn, test_case):
        if test_case in (
            'collection_has_active_venues',
            'collection_has_venue_with_no_active_spaces',
            'collection_has_deleted_venues',
        ):
            collection_id = await conn.fetchval(
                """
                select      c.collection_id
                from        collection c
                join        rel_organisation_collection roc on c.collection_id = roc.collection_id
                join        organisation o on roc.organisation_id = o.organisation_id
                join        venue v on o.organisation_id = v.organisation_id
                join        "space" s on v.venue_id = s.venue_id
                join        image i on i.entity_id = v.venue_id and i.entity_type = 'VENUE'::imageentitytypes
                where       v.is_active is true
                and         s.is_active is true
                order       by random()
                limit       1;
                """
            )

            if test_case == 'collection_has_venue_with_no_active_spaces':
                await conn.execute(
                    """
                    update  "space" s
                    set     is_active = false
                    where   s.space_id in (
                                select  s2.space_id
                                from    "space" s2
                                join    venue v on s2.venue_id = v.venue_id
                                join    organisation o on v.organisation_id = o.organisation_id
                                join    rel_organisation_collection roc on o.organisation_id = roc.organisation_id
                                join    collection c on roc.collection_id = c.collection_id
                                where   c.collection_id = $1
                            );
                    """,
                    collection_id,
                )
            if test_case == 'collection_has_deleted_venues':
                await conn.execute(
                    """
                    update  venue v
                    set     is_deleted = true
                    from    venue v2
                    join    organisation o on v2.organisation_id = o.organisation_id
                    join    rel_organisation_collection roc on o.organisation_id = roc.organisation_id
                    join    collection c on roc.collection_id = c.collection_id
                    where   c.collection_id = $1
                    and     v2.venue_id = v.venue_id;
                    """,
                    collection_id,
                )
        elif test_case == 'collection_has_no_active_venues':
            collection_id = await conn.fetchval(
                """
                select      c.collection_id
                from        collection c
                join        rel_organisation_collection roc on c.collection_id = roc.collection_id
                join        organisation o on roc.organisation_id = o.organisation_id
                join        venue v on o.organisation_id = v.organisation_id
                order by random()
                limit       1;
                """
            )
            await conn.execute(
                """
                update  venue v
                set     is_active = false
                where   v.venue_id in (
                            select  v2.venue_id
                            from    venue v2
                            join    organisation o on v2.organisation_id = o.organisation_id
                            join    rel_organisation_collection roc on o.organisation_id = roc.organisation_id
                            join    collection c on roc.collection_id = c.collection_id
                            where   c.collection_id = $1
                        );
                """,
                collection_id,
            )
        else:
            collection_id = await conn.fetchval(
                """
                select      c.collection_id
                from        collection c
                order by random()
                limit       1;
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
                delete from venue where organisation_id in (select organisation_id from organisations);
                """,
                collection_id,
            )
        assert collection_id
        return ExtractedCollectionIdProtocol(collection_id=collection_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'collection_has_active_venues',
            'collection_has_no_active_venues',
            'collection_has_no_venues',
            'collection_has_deleted_venues',
            'collection_has_venue_with_no_active_spaces',
        ],
    )
    async def test_all_collection_venues(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = AllCollectionVenues()

        extracted_collection_id_protocol = (
            await self._get_extracted_collection_id_protocol(conn, test_case)
        )
        store.input(extracted_collection_id_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, VenuesProtocol)
        assert bool(result.venues) == (
            test_case == 'collection_has_active_venues'
        )

        if test_case == 'collection_has_active_venues':
            assert result.venues[0].venue_type
            assert result.venues[0].venue_images


@pytest.mark.asyncio
class TestDeletedVenue:
    @staticmethod
    async def _get_account(conn, test_case):
        if test_case in ('venue_can_be_deleted', 'invalid_venue_id'):
            account = await conn.fetchrow(
                """
                select  a.*
                ,       r.role_type
                ,       aor.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    "role" r on aor.role_id = r.role_id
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
    async def _get_venue_id(conn):
        venue_id = await conn.fetchval(
            """
            select venue_id from venue order by random() limit 1;
            """
        )
        assert venue_id
        return venue_id

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('venue_can_be_deleted', not_raises(Exception)),
            ('invalid_venue_id', pytest.raises(NotFoundError)),
            ('user_not_vendor', pytest.raises(ApiAccessError)),
            ('deletion_not_allowed', pytest.raises(ApiAccessError)),
        ],
    )
    async def test_deleted_venue(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn, test_case)

        store = DeletedVenue(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        allowed_deleted_venue_protocol = AllowedDeletedVenueProtocol(
            is_allowed=test_case != 'deletion_not_allowed'
        )
        store.input(allowed_deleted_venue_protocol)
        assert not store.is_active()

        venue_id = (
            999999
            if test_case == 'invalid_venue_id'
            else await self._get_venue_id(conn)
        )

        if test_case == 'venue_can_be_deleted':
            # insert venue notification and action card
            await conn.execute(
                """
                insert into event_notification(
                    account_id, venue_id, organisation_id, event_type, event_status, event_name
                )
                values(
                    (select account_id from account where account_state = 'BOOKER'::accountstates limit 1),
                    $1,
                    (select organisation_id from venue where venue_id = $1),
                    'NOTIFICATION'::eventtypes,
                    'EXPIRED'::eventstatuses,
                    'booking_passed'
                ),
                (
                    (select account_id from account where account_state = 'VENDOR'::accountstates limit 1),
                    $1,
                    (select organisation_id from venue where venue_id = $1),
                    'ACTION'::eventtypes,
                    'ACTIVE'::eventstatuses,
                    'space_activated'
                );
                """,
                venue_id,
            )

        store.input(ExtractedVenueIdProtocol(venue_id=venue_id))
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, VenueProtocol)
            assert result.venue
            assert await conn.fetchval(
                """
                select  v.is_deleted
                from    venue v
                where   v.venue_id = $1;
                """,
                result.venue.venue_id,
            )

            # check if venue notifications are deleted
            assert not await conn.fetch(
                """
                select 1 from event_notification where venue_id = $1 and is_deleted is false;
                """,
                result.venue.venue_id,
            )


@pytest.mark.asyncio
class TestCreatedVenue:
    @staticmethod
    async def _get_account(conn, test_case):
        if test_case == 'is_vendor':
            account = await conn.fetchrow(
                """
                select      a.account_id
                ,           a.email
                ,           a.first_name
                ,           a.last_name
                ,           a.phone
                ,           a.is_subscribed
                ,           a.locale
                ,           a.social_networks
                ,           a.email_verified
                ,           a.phone_verified
                ,           a.is_pending_update
                ,           r.role_type
                ,           aor.organisation_id
                from        account a
                join        account_organisation_role aor on a.account_id = aor.account_id
                join        "role" r on aor.role_id = r.role_id
                limit       1;
                """
            )
        else:
            account = await conn.fetchrow(
                """
                select      a.account_id
                ,           a.email
                ,           a.first_name
                ,           a.last_name
                ,           a.phone
                ,           a.is_subscribed
                ,           a.locale
                ,           a.social_networks
                ,           a.email_verified
                ,           a.phone_verified
                ,           a.is_pending_update
                ,           null as role_type
                ,           null as organisation_id
                from        account a
                limit       1;
                """
            )
        assert account
        return AccountModel(**account)

    @staticmethod
    def _get_extracted_venue_fields_protocol():
        fields = VENUE_JSON_DATA.copy()
        fields.pop('venue_type')

        return ExtractedVenueCreationFieldsProtocol(
            venue_fields=VenueInputModel(**fields)
        )

    @staticmethod
    def _get_valid_role_id_protocol():
        role = {
            'role_id': 1,
            'role_type': 'OWNER',
            'role_name': 'Knhtbm3bL7ldcoPNtilGVIwgM7EhNFS1wV7ZHZ',
        }
        return RoleProtocol(role=RoleModel(**role))

    @staticmethod
    def _get_valid_saved_place_protocol():
        record = {
            'geo_id': 1,
            'place_id': 'YRYbI7Dy',
            'longitude': 1.8406753103705888,
            'latitude': 10.891605020345787,
            'city': 'K',
            'street': 'rgG2f6Mh',
            'street_number': 'vZ0Mex',
            'region': 'I',
            'address': 'axvj2MzOCuZ',
            'postal_code': 'bTpRYXH',
            'country_code': 'NL',
        }
        record = GeoModel(**record)
        return SavedPlaceProtocol(place_geo=record, is_saved=True, raw_data={})

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('is_vendor', not_raises(Exception)),
            ('user_is_not_a_vendor', pytest.raises(ApiAccessError)),
        ],
    )
    async def test_created_venue(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn, test_case)

        store = CreatedVenue(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_fields_protocol = self._get_extracted_venue_fields_protocol()
        store.input(extracted_fields_protocol)
        assert not store.is_active()

        saved_place_protocol = self._get_valid_saved_place_protocol()
        store.input(saved_place_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, VenueProtocol)
            assert result.venue
            assert not result.venue.venue_images
            assert result.venue.venue_type == VenueType.BUSINESS

            # newly created venues must be inactive (unpublished)
            assert not result.venue.is_active


@pytest.mark.asyncio
class TestUpdatedVenue:
    @staticmethod
    async def _get_account(conn, test_case):
        if test_case in (
            'happy_path',
            'venue_rules_added',
            'invalid_venue_id',
            'venue_type_changed',
            'venue_deactivated',
        ):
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
    def _get_venue_updated_fields_protocol(test_case):
        data = VENUE_JSON_DATA.copy()
        data.pop('venue_type')
        data['is_active'] = test_case != 'venue_deactivated'

        if test_case == 'venue_type_changed':
            data['venue_type'] = VenueType.BUSINESS.value
        elif test_case == 'venue_rules_added':
            data['venue_rules'] = 'Test rules'

        return ExtractedVenueUpdatingFieldsProtocol(
            venue_fields=VenueUpdateInputModel(**data)
        )

    @staticmethod
    def _get_valid_saved_place_protocol():
        record = {
            'geo_id': 1,
            'place_id': 'YRYbI7Dy',
            'longitude': 1.8406753103705888,
            'latitude': 10.891605020345787,
            'city': 'K',
            'street': 'rgG2f6Mh',
            'street_number': 'vZ0Mex',
            'region': 'I',
            'address': 'axvj2MzOCuZ',
            'postal_code': 'bTpRYXH',
            'country_code': 'NL',
        }
        record = GeoModel(**record)
        return SavedPlaceProtocol(place_geo=record, is_saved=True, raw_data={})

    @staticmethod
    def _get_venue_fields_protocol_for_status_update():
        return ExtractedVenueUpdatingFieldsProtocol(
            venue_fields=VenueUpdateInputModel(is_active=False)
        )

    @staticmethod
    async def _get_venue(conn):
        venue = await conn.fetchrow(
            """
            select  v.*
            from    venue v
            join    working_time wt on v.venue_id = wt.venue_id
            join    image i on v.venue_id = i.entity_id and i.entity_type = 'VENUE'::imageentitytypes
            join    "space" s on v.venue_id = s.venue_id
            order   by random()
            limit   1;
            """
        )
        assert venue
        return venue

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('happy_path', not_raises(Exception)),
            ('venue_type_changed', not_raises(Exception)),
            ('venue_rules_added', not_raises(Exception)),
            ('venue_deactivated', not_raises(Exception)),
            ('invalid_venue_id', pytest.raises(NotFoundError)),
            ('user_is_not_vendor', pytest.raises(ApiAccessError)),
        ],
    )
    async def test_updated_venue(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn, test_case)

        store = UpdatedVenue(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        venue = await self._get_venue(conn)
        venue_id = (
            999999 if test_case == 'invalid_venue_id' else venue['venue_id']
        )
        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()

        extracted_update_fields_protocol = (
            self._get_venue_updated_fields_protocol(test_case)
        )
        store.input(extracted_update_fields_protocol)
        assert not store.is_active()

        saved_place_protocol = self._get_valid_saved_place_protocol()
        store.input(saved_place_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, VenueProtocol)
            assert result.venue

            assert result.venue.venue_name == VENUE_JSON_DATA['venue_name']
            assert result.venue.venue_images
            assert result.venue.is_active == (test_case != 'venue_deactivated')

            if test_case == 'venue_type_changed':
                assert result.venue.venue_type == VenueType.BUSINESS
            else:
                assert result.venue.venue_type == venue['venue_type']

            if test_case == 'venue_rules_added':
                assert result.venue.venue_rules

            # https://asq.atlassian.net/browse/WM-3602
            # check the space SEO h1 got updated after venue name update
            space_seo_h1 = await conn.fetchval(
                """
                select  ss.h1
                from    space_seo ss
                join    "space" s on ss.space_id = s.space_id
                join    venue v on s.venue_id = v.venue_id
                where   v.venue_id = $1
                limit   1;
                """,
                result.venue.venue_id,
            )
            assert VENUE_JSON_DATA['venue_name'] in space_seo_h1

    async def test_output_success_deactivate_venue(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn, 'happy_path')

        store = UpdatedVenue(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        venue_id = await conn.fetchval(
            """
            select  v.venue_id
            from    venue v
            join    working_time wt on v.venue_id = wt.venue_id
            join    image i on v.venue_id = i.entity_id and i.entity_type = 'VENUE'::imageentitytypes
            order   by random ()
            limit   1;
            """
        )
        assert venue_id

        store.input(ExtractedVenueIdProtocol(venue_id=venue_id))
        assert not store.is_active()

        store.input(self._get_venue_fields_protocol_for_status_update())
        assert not store.is_active()

        saved_place_protocol = self._get_valid_saved_place_protocol()
        store.input(saved_place_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, VenueProtocol)
        assert result.venue
        assert not result.venue.is_active
        assert result.venue.venue_images

        # check the working time is not deleted
        # https://asq.atlassian.net/browse/WM-1639
        working_time = await conn.fetch(
            """
            select * from working_time where venue_id = $1;
            """,
            venue_id,
        )
        assert working_time
