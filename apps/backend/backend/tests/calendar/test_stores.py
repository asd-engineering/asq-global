"""
backend.tests.calendar.test_stores
"""

import enum
import itertools
import json
from datetime import datetime, timedelta, date
from urllib.parse import urlparse, parse_qs

import jwt
import pytest
import pytz
from aiohttp.test_utils import make_mocked_request
from buildpg import V, Values
from pycronofy import Client

from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.account.types import LocaleType
from backend.apps.base.protocols import IntroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingEditModeProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import (
    BookingProtocol,
    BookingsProtocol,
)
from backend.apps.booking.types import BookingStatusTypes
from backend.apps.booking.validators.models import BookingEditModeModel
from backend.apps.calendar.extractors.protocols import (
    ExtractedNotificationDetailsProtocol,
    ExtractedCalendarRequestFieldsProtocol,
    ExtractedCalendarDataProtocol,
)
from backend.apps.calendar.models import (
    MultipleCalendarClientsModel,
    CalendarEventModel,
    CalendarModel,
)
from backend.apps.calendar.stores.all_calendars import (
    AllAccountCalendars,
    AllExternalCalendars,
    AllSpaceCalendars,
    AllExternalCalendarsByProviderName,
    AllCalendarsByBookingId,
    AllCalendarsBySpaceIds,
)
from backend.apps.calendar.stores.calendar_availability import (
    CalendarToAvailabilitySync,
)
from backend.apps.calendar.stores.calendar_client import (
    CalendarClient,
    CalendarClients,
    cipher_token,
    decipher_token,
)
from backend.apps.calendar.stores.calendar_events import (
    NotificationEvents,
    CalendarEventsByCalendarId,
)
from backend.apps.calendar.stores.created_auth_code_link import (
    CreatedAuthCodeLink,
)
from backend.apps.calendar.stores.created_availability_calendar_reference import (
    CreatedAvailabilityCalendarReference,
)
from backend.apps.calendar.stores.created_calendar import (
    CreatedCalendar,
    CreatedAccountSpaceCalendar,
)
from backend.apps.calendar.stores.created_calendar_event import (
    CreatedCalendarBookings,
    CreatedCalendarAvailability,
    AvailabilityToMultipleCalendars,
    BookingToMultipleCalendars,
)
from backend.apps.calendar.stores.created_calendar_notification_channel import (
    CreatedCalendarNotificationChannel,
)
from backend.apps.calendar.stores.deleted_calendar_event import (
    DeletedCalendarBookingEvent,
)
from backend.apps.calendar.stores.deleted_calendars import DeletedCalendars
from backend.apps.calendar.stores.extended_calendar_permissions import (
    ExtendedCalendarPermissionsLink,
)
from backend.apps.calendar.stores.protocols import (
    CalendarsProtocol,
    CalendarEventsProtocol,
    AuthCodeLinkProtocol,
    CalendarProtocol,
    DeletedCalendarsProtocol,
    CalendarNotificationProtocol,
    CalendarClientProtocol,
    CalendarClientsProtocol,
    SingleSpaceCalendarAccessProtocol,
    MultipleSpaceCalendarAccessProtocol,
    SpacesCalendarDataProtocol,
    WebhookPayloadProtocol,
)
from backend.apps.calendar.stores.removed_availability_calendar_reference import (
    RemovedAvailabilityCalendarReference,
)
from backend.apps.calendar.stores.saved_webhook_payload import (
    SavedWebhookPayload,
)
from backend.apps.calendar.stores.space_calendar_access import (
    SingleSpaceCalendarAccess,
    MultipleSpaceCalendarAccess,
)
from backend.apps.calendar.stores.space_calendar_event import (
    SpaceCalendarBookings,
    SpaceCalendarAvailability,
)
from backend.apps.calendar.stores.spaces_calendar_data import (
    SpacesCalendarData,
)
from backend.apps.calendar.stores.specific_calendar import (
    SpecificExternalCalendarById,
)
from backend.apps.calendar.stores.unlinked_calendar import UnlinkedCalendar
from backend.apps.calendar.stores.updated_calendar_event import (
    RestoredCalendarBookingEvents,
    RestoredCalendarAvailabilityEvents,
    UpdatedCalendarAvailabilityEvents,
)
from backend.apps.calendar.types import (
    CalendarNotificationType,
    CalendarProviderType,
)
from backend.apps.calendar.validators.models import (
    CalendarRequestFields,
    SpaceCalendarAccessModel,
    CalendarNotificationDetailsModel,
)
from backend.apps.space.extractors.protocols import (
    ExtractedSpaceIdProtocol,
    ExtractedSpaceIdsProtocol,
)
from backend.apps.space.models import SpaceAvailability, SpaceModel
from backend.apps.space.stores.protocols import (
    SpacesAvailabilityProtocol,
    SpaceProtocol,
)
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.main import settings
from backend.tests.calendar_client_mock import (
    DUMMY_CALENDAR_PROFILE_ID,
    DUMMY_CALENDAR_ACCESS_TOKEN,
    DUMMY_CALENDAR_REFRESH_TOKEN,
    DUMMY_CALENDAR_PROVIDER_NAME,
    DUMMY_CALENDAR_ID,
    DUMMY_CALENDAR,
    DUMMY_AUTH_CODE,
    DUMMY_CALENDAR_EVENT_UID,
)
from backend.tests.conftest import not_raises, truncate_table
from backend.utils.exceptions import (
    RecordCreatingError,
    RecordReadingError,
    RecordUpdatingError,
)


class AllCalendarsTestCase(enum.Enum):
    CALENDARS_FOR_ANOTHER_SPACES = enum.auto()
    CALENDARS_FOR_DIFFERENT_ACCOUNT = enum.auto()
    HAS_CALENDARS_BUT_NOT_SYNCHRONIZED = enum.auto()
    HAS_NO_ACCOUNT_PROVIDED = enum.auto()
    HAS_NO_BOOKING_PROVIDED = enum.auto()
    HAS_NO_CALENDARS = enum.auto()
    HAS_NO_SPACE_ID_PROVIDED = enum.auto()
    HAS_NO_SPACES_AVAILABILITY_RECORD = enum.auto()
    HAS_NO_SYNCHRONIZED_CALENDARS = enum.auto()
    HAS_SYNCHRONIZED_CALENDARS = enum.auto()
    HAS_SYNCHRONIZED_CALENDARS_BUT_DELETED = enum.auto()
    MULTIPLE_AVAILABILITY_SPACE = enum.auto()
    MULTIPLE_CALENDAR_CLIENTS = enum.auto()
    SINGLE_AVAILABILITY_SPACE = enum.auto()
    SINGLE_CALENDAR_CLIENT = enum.auto()
    DO_NOT_RAISE_ERROR = enum.auto()


@pytest.mark.asyncio
class TestAllSpaceCalendars:
    @staticmethod
    async def _get_space_id(conn, account_id):
        if not account_id:
            return await conn.fetchval(
                """
                select space_id from "space" order by random() limit 1;
                """
            )

        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            where   a.account_id = $1
            order by random()
            limit   1;
            """,
            account_id,
        )
        assert space_id
        return space_id

    @staticmethod
    async def _prepare_data(conn, test_case, account_id, space_id):
        if test_case == AllCalendarsTestCase.HAS_NO_ACCOUNT_PROVIDED:
            return

        if test_case == AllCalendarsTestCase.CALENDARS_FOR_ANOTHER_SPACES:
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                where   s.space_id != $1
                order by random()
                limit   1;
                """,
                space_id,
            )

        if test_case in (
            AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS,
            AllCalendarsTestCase.HAS_CALENDARS_BUT_NOT_SYNCHRONIZED,
            AllCalendarsTestCase.CALENDARS_FOR_ANOTHER_SPACES,
        ):
            # insert calendar records
            space_calendar_access = await conn.fetchrow(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                    provider_service
                )
                select  $1, $2, $3, $4, $5, now(), $6, 'google'
                returning *;
                """,
                account_id,
                space_id,
                DUMMY_CALENDAR_PROFILE_ID,
                DUMMY_CALENDAR_ACCESS_TOKEN,
                DUMMY_CALENDAR_REFRESH_TOKEN,
                DUMMY_CALENDAR_PROVIDER_NAME,
            )
            assert space_calendar_access

            await conn.execute(
                """
                insert into space_calendar(
                    space_id, calendar_id, space_calendar_access_id, calendar_name, is_synchronized
                )
                select  $1, $2, $3, 'Test calendar', $4
                """,
                space_id,
                DUMMY_CALENDAR_ID,
                space_calendar_access['space_calendar_access_id'],
                test_case
                in (AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS,),
            )

    @pytest.mark.parametrize(
        'test_case',
        [
            AllCalendarsTestCase.HAS_NO_ACCOUNT_PROVIDED,
            AllCalendarsTestCase.HAS_NO_SPACE_ID_PROVIDED,
            AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS,
            AllCalendarsTestCase.HAS_CALENDARS_BUT_NOT_SYNCHRONIZED,
            AllCalendarsTestCase.HAS_NO_CALENDARS,
            AllCalendarsTestCase.CALENDARS_FOR_ANOTHER_SPACES,
        ],
    )
    async def test_all_space_calendars(
        self, test_case, db_protocol_rollback, get_vendor
    ):
        conn = db_protocol_rollback.connection
        account, account_id, space_id = None, None, None

        if test_case != AllCalendarsTestCase.HAS_NO_ACCOUNT_PROVIDED:
            account = get_vendor
            account_id = account.account_id

        await truncate_table(conn, 'space_calendar_access', is_cascade=True)

        req = make_mocked_request('POST', '/')
        req['account'] = account

        store = AllSpaceCalendars(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if test_case != AllCalendarsTestCase.HAS_NO_SPACE_ID_PROVIDED:
            space_id = await self._get_space_id(conn, account_id)
        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        await self._prepare_data(conn, test_case, account_id, space_id)

        result = await store.output()
        assert isinstance(result, CalendarsProtocol)
        assert bool(result.calendars) == (
            test_case
            in (
                AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS,
                AllCalendarsTestCase.HAS_CALENDARS_BUT_NOT_SYNCHRONIZED,
            )
        )


@pytest.mark.asyncio
class TestAllCalendarsByBookingId:
    @staticmethod
    async def _get_booking(conn, test_case):
        if test_case == AllCalendarsTestCase.HAS_NO_BOOKING_PROVIDED:
            return

        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "space" s on b.space_id = s.space_id
            where   b.slot_start is not null and b.slot_end is not null and b.space_id is not null
            order by random()
            limit   1;
            """,
        )
        assert booking
        return booking

    @staticmethod
    async def _prepare_data(conn, test_case, booking):
        if test_case == AllCalendarsTestCase.HAS_NO_BOOKING_PROVIDED:
            return

        if test_case in (
            AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS,
            AllCalendarsTestCase.HAS_CALENDARS_BUT_NOT_SYNCHRONIZED,
        ):
            # insert calendar records
            space_calendar_access = await conn.fetchrow(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                    provider_service
                )
                values(
                    (select account_id from account order by random() limit 1),
                    (select space_id from booking where booking_id = $1),
                    $2, $3, $4, now(), $5, 'google'
                )
                returning *;
                """,
                booking['booking_id'],
                DUMMY_CALENDAR_PROFILE_ID,
                DUMMY_CALENDAR_ACCESS_TOKEN,
                DUMMY_CALENDAR_REFRESH_TOKEN,
                DUMMY_CALENDAR_PROVIDER_NAME,
            )
            assert space_calendar_access

            await conn.execute(
                """
                insert into space_calendar(
                    space_id, calendar_id, space_calendar_access_id, calendar_name, is_synchronized
                )
                select  $1, $2, $3, 'Test calendar', $4
                """,
                space_calendar_access['space_id'],
                DUMMY_CALENDAR_ID,
                space_calendar_access['space_calendar_access_id'],
                test_case
                in (AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS,),
            )

    @pytest.mark.parametrize(
        'test_case',
        [
            AllCalendarsTestCase.HAS_NO_BOOKING_PROVIDED,
            AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS,
            AllCalendarsTestCase.HAS_CALENDARS_BUT_NOT_SYNCHRONIZED,
        ],
    )
    async def test_all_calendars_by_booking_id(
        self, test_case, db_protocol_rollback
    ):
        conn = db_protocol_rollback.connection
        booking = await self._get_booking(conn, test_case)

        await truncate_table(conn, 'space_calendar_access', is_cascade=True)

        store = AllCalendarsByBookingId()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        booking_protocol = BookingProtocol(
            booking=BookingModel(**booking) if booking else None
        )
        store.input(booking_protocol)
        assert store.is_active()

        await self._prepare_data(conn, test_case, booking)

        result = await store.output()
        assert isinstance(result, CalendarsProtocol)
        assert bool(result.calendars) == (
            test_case in (AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS,)
        )


@pytest.mark.asyncio
class TestAllCalendarsBySpaceIds:
    @staticmethod
    async def _get_spaces_availability(conn, test_case):
        if test_case == AllCalendarsTestCase.HAS_NO_SPACES_AVAILABILITY_RECORD:
            return []

        limit = (
            1
            if test_case == AllCalendarsTestCase.SINGLE_AVAILABILITY_SPACE
            else 5
        )

        spaces_availability = await conn.fetch(
            """
            select  distinct on (sa.space_id) sa.*
            from    space_availability sa
            join    "space" s on sa.space_id = s.space_id
            order by sa.space_id
            limit   $1;
            """,
            limit,
        )
        assert len(spaces_availability) == limit
        return spaces_availability

    @staticmethod
    async def _prepare_data(conn, test_case, spaces_availability, get_vendor):
        if test_case == AllCalendarsTestCase.HAS_NO_SPACES_AVAILABILITY_RECORD:
            return

        if test_case in (
            AllCalendarsTestCase.SINGLE_AVAILABILITY_SPACE,
            AllCalendarsTestCase.MULTIPLE_AVAILABILITY_SPACE,
        ):
            spaces_availability_ids = [
                availability['space_availability_id']
                for availability in spaces_availability
            ]
            where_clause = V('sa.space_availability_id').in_(
                Values(*spaces_availability_ids)
            )

            # insert calendar records
            space_calendar_access = await conn.fetch_b(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                    provider_service
                )
                select  :account_id
                ,       sa.space_id
                ,       :profile_id, :access_token, :refresh_token, now(), :provider_name, 'google'
                from    space_availability sa
                where   :where
                returning *;
                """,
                account_id=get_vendor.account_id,
                where=where_clause,
                profile_id=DUMMY_CALENDAR_PROFILE_ID,
                access_token=DUMMY_CALENDAR_ACCESS_TOKEN,
                refresh_token=DUMMY_CALENDAR_REFRESH_TOKEN,
                provider_name=DUMMY_CALENDAR_PROVIDER_NAME,
            )
            assert space_calendar_access

            await conn.execute_b(
                """
                insert into space_calendar(
                    space_id, calendar_id, space_calendar_access_id, calendar_name, is_synchronized
                )
                select  sca.space_id
                ,       concat(:calendar_id::varchar, sca.space_calendar_access_id::varchar)
                ,       sca.space_calendar_access_id
                ,       'Test calendar'
                ,       :is_synchronized
                from    space_calendar_access sca
                """,
                calendar_id=DUMMY_CALENDAR_ID,
                is_synchronized=(
                    test_case
                    in (
                        AllCalendarsTestCase.SINGLE_AVAILABILITY_SPACE,
                        AllCalendarsTestCase.MULTIPLE_AVAILABILITY_SPACE,
                    )
                ),
            )

    @pytest.mark.parametrize(
        'test_case',
        [
            AllCalendarsTestCase.SINGLE_AVAILABILITY_SPACE,
            AllCalendarsTestCase.MULTIPLE_AVAILABILITY_SPACE,
            AllCalendarsTestCase.HAS_NO_SPACES_AVAILABILITY_RECORD,
            AllCalendarsTestCase.HAS_NO_SYNCHRONIZED_CALENDARS,
        ],
    )
    async def test_all_calendars_by_space_ids(
        self, test_case, db_protocol_rollback, get_vendor
    ):
        conn = db_protocol_rollback.connection

        await conn.execute(
            """
            delete from space_calendar_access;
            """
        )

        spaces_availability = await self._get_spaces_availability(
            conn, test_case
        )

        store = AllCalendarsBySpaceIds()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        spaces_availability_protocol = SpacesAvailabilityProtocol(
            spaces_availability=[
                SpaceAvailability(**event) for event in spaces_availability
            ]
        )
        store.input(spaces_availability_protocol)
        assert store.is_active()

        await self._prepare_data(
            conn, test_case, spaces_availability, get_vendor
        )

        result = await store.output()
        assert isinstance(result, CalendarsProtocol)
        assert bool(result.calendars) == (
            test_case
            in (
                AllCalendarsTestCase.SINGLE_AVAILABILITY_SPACE,
                AllCalendarsTestCase.MULTIPLE_AVAILABILITY_SPACE,
            )
        )


@pytest.mark.asyncio
class TestAllAccountCalendars:
    @staticmethod
    async def _get_space_id(conn, account_id):
        if not account_id:
            return

        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            where   a.account_id = $1
            order by random()
            limit   1;
            """,
            account_id,
        )
        assert space_id
        return space_id

    @staticmethod
    async def _get_account(conn, test_case, get_vendor):
        if test_case == AllCalendarsTestCase.CALENDARS_FOR_DIFFERENT_ACCOUNT:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    venue v on o.organisation_id = v.organisation_id
                join    "space" s on v.venue_id = s.venue_id
                where   a.account_id != $1
                order by random()
                limit   1;
                """,
                get_vendor.account_id,
            )
            account = AccountModel(**account)
            assert account
        elif test_case == AllCalendarsTestCase.HAS_NO_ACCOUNT_PROVIDED:
            account = None
        else:
            account = get_vendor
        return account

    @pytest.mark.parametrize(
        'test_case',
        [
            AllCalendarsTestCase.HAS_NO_SYNCHRONIZED_CALENDARS,
            AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS,
            AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS_BUT_DELETED,
            AllCalendarsTestCase.CALENDARS_FOR_DIFFERENT_ACCOUNT,
            AllCalendarsTestCase.HAS_NO_ACCOUNT_PROVIDED,
        ],
    )
    async def test_all_account_calendars(
        self, test_case, db_protocol_rollback, get_vendor, account_protocol
    ):
        conn = db_protocol_rollback.connection

        store = AllAccountCalendars()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        account = await self._get_account(conn, test_case, get_vendor)
        extracted_account_protocol = AccountProtocol(account=account)
        store.input(extracted_account_protocol)
        assert store.is_active()
        account_id = account.account_id if account else None

        space_id = await self._get_space_id(conn, account_id)

        if test_case in (
            AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS,
            AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS_BUT_DELETED,
        ):
            calendar_access = await conn.fetchrow(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                    provider_service
                )
                select $1, $2, $3, $4, $5, now(), 'google', 'google'
                returning *;
                """,
                account_id,
                space_id,
                DUMMY_CALENDAR_ID,
                DUMMY_CALENDAR_ACCESS_TOKEN,
                DUMMY_CALENDAR_REFRESH_TOKEN,
            )
            assert calendar_access
            calendar = await conn.fetchrow(
                """
                insert into space_calendar(
                    space_id, calendar_id, space_calendar_access_id, calendar_name, is_synchronized, is_deleted
                )
                select  $1, $2, $3, 'Test calendar', $4, $5
                returning *;
                """,
                calendar_access['space_id'],
                DUMMY_CALENDAR_ID,
                calendar_access['space_calendar_access_id'],
                test_case
                in (
                    AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS,
                    AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS_BUT_DELETED,
                ),
                test_case
                == AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS_BUT_DELETED,
            )
            assert calendar

        result = await store.output()
        assert isinstance(result, CalendarsProtocol)

        if test_case == AllCalendarsTestCase.HAS_SYNCHRONIZED_CALENDARS:
            assert result.calendars
            calendar = result.calendars[0]
            assert calendar.calendar_id == DUMMY_CALENDAR_ID
            assert calendar.space_id == space_id
            assert calendar.is_synchronized
        else:
            assert not result.calendars


@pytest.mark.asyncio
class TestAllExternalCalendars:
    @pytest.mark.parametrize(
        'test_case',
        [
            AllCalendarsTestCase.SINGLE_CALENDAR_CLIENT,
            AllCalendarsTestCase.MULTIPLE_CALENDAR_CLIENTS,
            AllCalendarsTestCase.DO_NOT_RAISE_ERROR,
        ],
    )
    async def test_all_external_calendars(
        self,
        test_case,
        mocked_calendar_client,  # conftest fixture
        corrupted_calendar_client,  # conftest fixture
    ):
        store = AllExternalCalendars(
            raise_error=False
            if test_case == AllCalendarsTestCase.DO_NOT_RAISE_ERROR
            else True
        )

        if test_case == AllCalendarsTestCase.SINGLE_CALENDAR_CLIENT:
            calendar_client_protocol = CalendarClientProtocol(
                client=mocked_calendar_client
            )
            store.input(calendar_client_protocol)
        elif test_case == AllCalendarsTestCase.MULTIPLE_CALENDAR_CLIENTS:
            calendar_clients_protocol = CalendarClientsProtocol(
                clients=[
                    MultipleCalendarClientsModel.model_validate(
                        {
                            'client': mocked_calendar_client,
                            'calendar_id': DUMMY_CALENDAR_ID + str(i),
                        }
                    )
                    for i in range(2)
                ]
            )
            store.input(calendar_clients_protocol)
        else:
            calendar_client_protocol = CalendarClientProtocol(
                client=corrupted_calendar_client
            )
            store.input(calendar_client_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CalendarsProtocol)

        if test_case == AllCalendarsTestCase.DO_NOT_RAISE_ERROR:
            assert not result.calendars
        else:
            assert (
                len(result.calendars) == 3
                if test_case == AllCalendarsTestCase.SINGLE_CALENDAR_CLIENT
                else 6
            )


class AllExternalCalendarsByProviderNameTestCase(enum.Enum):
    PROVIDER_NAME_GOOGLE = enum.auto()
    PROVIDER_NAME_OUTLOOK = enum.auto()
    NO_PROVIDER_NAME_PROVIDED = enum.auto()
    NO_SPACE_ID_PROVIDED = enum.auto()
    PROVIDER_NAME_GOOGLE_BUT_SYNCED_TO_ANOTHER_SPACE = enum.auto()
    PROVIDER_NAME_GOOGLE_PREVIOUSLY_SYNCED = enum.auto()


@pytest.mark.asyncio
class TestAllExternalCalendarsByProviderName:
    @staticmethod
    def _get_extracted_calendar_request_fields_protocol(
        test_case, provider_name, space_id
    ):
        if (
            test_case
            == AllExternalCalendarsByProviderNameTestCase.NO_SPACE_ID_PROVIDED
        ):
            space_id = None
        elif (
            test_case
            == AllExternalCalendarsByProviderNameTestCase.PROVIDER_NAME_GOOGLE_BUT_SYNCED_TO_ANOTHER_SPACE
        ):
            space_id += 1

        fields = {
            'provider_name': provider_name,
            'space_id': space_id,
        }
        return ExtractedCalendarRequestFieldsProtocol(
            calendar_request_fields=CalendarRequestFields.model_validate(
                fields
            )
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                AllExternalCalendarsByProviderNameTestCase.PROVIDER_NAME_GOOGLE,
                not_raises(Exception),
            ),
            (
                AllExternalCalendarsByProviderNameTestCase.PROVIDER_NAME_OUTLOOK,
                not_raises(Exception),
            ),
            (
                AllExternalCalendarsByProviderNameTestCase.NO_PROVIDER_NAME_PROVIDED,
                pytest.raises(RecordReadingError),
            ),
            (
                AllExternalCalendarsByProviderNameTestCase.NO_SPACE_ID_PROVIDED,
                pytest.raises(RecordReadingError),
            ),
            (
                AllExternalCalendarsByProviderNameTestCase.PROVIDER_NAME_GOOGLE_BUT_SYNCED_TO_ANOTHER_SPACE,
                not_raises(Exception),
            ),
            (
                AllExternalCalendarsByProviderNameTestCase.PROVIDER_NAME_GOOGLE_PREVIOUSLY_SYNCED,
                not_raises(Exception),
            ),
        ],
    )
    async def test_all_external_calendars_by_provider_name(
        self,
        test_case,
        expected_error,
        mocked_calendar_client,
        db_protocol_rollback,
        get_vendor,
    ):
        conn = db_protocol_rollback.connection

        # get any space id
        space_id = await conn.fetchval(
            """select space_id from "space" order by random() limit 1;"""
        )
        assert space_id

        provider_name_map = {
            AllExternalCalendarsByProviderNameTestCase.PROVIDER_NAME_GOOGLE: CalendarProviderType.GOOGLE,
            AllExternalCalendarsByProviderNameTestCase.PROVIDER_NAME_OUTLOOK: CalendarProviderType.OUTLOOK,
            AllExternalCalendarsByProviderNameTestCase.PROVIDER_NAME_GOOGLE_BUT_SYNCED_TO_ANOTHER_SPACE: (
                CalendarProviderType.GOOGLE
            ),
            AllExternalCalendarsByProviderNameTestCase.PROVIDER_NAME_GOOGLE_PREVIOUSLY_SYNCED: (
                CalendarProviderType.GOOGLE
            ),
        }

        store = AllExternalCalendarsByProviderName()

        calendar_client_protocol = CalendarClientProtocol(
            client=mocked_calendar_client
        )
        store.input(calendar_client_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_calendar_request_fields_protocol = (
            self._get_extracted_calendar_request_fields_protocol(
                test_case, provider_name_map.get(test_case), space_id
            )
        )
        store.input(extracted_calendar_request_fields_protocol)
        assert store.is_active()

        if (
            test_case
            == AllExternalCalendarsByProviderNameTestCase.PROVIDER_NAME_GOOGLE_BUT_SYNCED_TO_ANOTHER_SPACE
        ):
            # create account_space_calendar_record for another space
            space_calendar_access = await conn.fetchrow(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                    provider_service
                )
                values(
                    (select account_id from account order by random() limit 1),
                    $1, $2, $3, $4, now(), $5, 'google'
                )
                returning *;
                """,
                space_id,
                DUMMY_CALENDAR_PROFILE_ID,
                DUMMY_CALENDAR_ACCESS_TOKEN,
                DUMMY_CALENDAR_REFRESH_TOKEN,
                provider_name_map.get(test_case),
            )
            assert space_calendar_access

            await conn.execute(
                """
                insert into space_calendar(
                    space_id, calendar_id, space_calendar_access_id, calendar_name
                )
                values(
                    $1,
                    $2,
                    $3,
                    'Test calendar name'
                );
                """,
                space_calendar_access['space_id'],
                DUMMY_CALENDAR_ID,
                space_calendar_access['space_calendar_access_id'],
            )

        with expected_error:
            result = await store.output()
            assert isinstance(result, CalendarsProtocol)

            if (
                test_case
                == AllExternalCalendarsByProviderNameTestCase.PROVIDER_NAME_GOOGLE_BUT_SYNCED_TO_ANOTHER_SPACE
            ):
                assert not result.calendars
            else:
                assert result.calendars

                # check the results are filtered by the calendar provider name
                assert len(result.calendars) == 1
                calendar = result.calendars[0]
                assert calendar.calendar_id == DUMMY_CALENDAR_ID
                assert calendar.provider_name == provider_name_map.get(
                    test_case
                )


class CalendarAvailabilityTestCase(enum.Enum):
    NEW_AVAILABILITY_EVENT_ADDED_SYNC_FLOW = enum.auto()
    EXISTING_AVAILABILITY_EVENT_CHANGED_SYNC_FLOW = enum.auto()
    NEW_AVAILABILITY_EVENT_ADDED_WEBHOOK_FLOW = enum.auto()
    EXISTING_AVAILABILITY_EVENT_CHANGED_WEBHOOK_FLOW = enum.auto()
    EXISTING_AVAILABILITY_EVENT_REMOVED = enum.auto()
    INCOMING_EVENTS_NOT_MATCHING = enum.auto()
    ALL_EVENTS_DELETED_BUT_CALENDAR_IS_NOT = enum.auto()
    ALL_EVENTS_DELETED_AND_CALENDAR_TOO = enum.auto()
    NO_CALENDARS = enum.auto()
    NO_CLIENTS = enum.auto()
    NO_AVAILABILITY = enum.auto()
    ONLY_OPENED_SLOTS = enum.auto()
    ONLY_CLOSED_SLOTS = enum.auto()
    MIXED_SLOTS = enum.auto()
    ONLY_ONE_SLOT_FROM_ONE_SPACE = enum.auto()
    TWO_SLOTS_CLOSED_BUT_ONE_CALENDAR_IS_NOT_SYNCHRONIZED = enum.auto()
    ONE_CLIENT_NOT_FOUND = enum.auto()
    DUPLICATED_EVENTS_BY_UID = enum.auto()
    DUPLICATED_EVENTS_BY_ID = enum.auto()
    EVENT_START_EQUALS_EVENT_END = enum.auto()


@pytest.mark.asyncio
class TestCalendarToAvailabilitySync:
    _start = datetime.now(tz=pytz.utc) + timedelta(hours=1)
    _end = datetime.now(tz=pytz.utc) + timedelta(hours=2)

    def _get_calendar_events_protocol(self, test_case):
        if test_case not in (
            CalendarAvailabilityTestCase.INCOMING_EVENTS_NOT_MATCHING,
            CalendarAvailabilityTestCase.EVENT_START_EQUALS_EVENT_END,
        ):
            created = datetime.now()
            deleted = test_case in [
                CalendarAvailabilityTestCase.EXISTING_AVAILABILITY_EVENT_REMOVED,
                CalendarAvailabilityTestCase.ALL_EVENTS_DELETED_BUT_CALENDAR_IS_NOT,
                CalendarAvailabilityTestCase.ALL_EVENTS_DELETED_AND_CALENDAR_TOO,
            ]

            event = CalendarEventModel.model_validate(
                {
                    'calendar_id': DUMMY_CALENDAR_ID,
                    'event_id': None,
                    'event_uid': 'evt_external_60758e3de2bed215fe1acd22',
                    'summary': 'Summary',
                    'description': 'Description',
                    'start': self._start,
                    'end': self._end,
                    'deleted': deleted,
                    'created': created,
                    'updated': created
                    if test_case
                    in (
                        CalendarAvailabilityTestCase.NEW_AVAILABILITY_EVENT_ADDED_SYNC_FLOW,
                        CalendarAvailabilityTestCase.NEW_AVAILABILITY_EVENT_ADDED_WEBHOOK_FLOW,
                    )
                    else datetime.now(),
                    'attendees': None,
                }
            )
        elif (
            test_case
            == CalendarAvailabilityTestCase.EVENT_START_EQUALS_EVENT_END
        ):
            event = CalendarEventModel.model_validate(
                {
                    'calendar_id': DUMMY_CALENDAR_ID,
                    'event_id': '8188ab2',
                    'event_uid': None,
                    'summary': 'Summary',
                    'description': 'Description',
                    'start': self._start,
                    'end': self._start,
                    'deleted': False,
                    'created': datetime.now(),
                    'updated': datetime.now(),
                    'attendees': None,
                }
            )
        else:
            event = CalendarEventModel.model_validate(
                {
                    'calendar_id': DUMMY_CALENDAR_ID,
                    'event_id': '8188ab2',
                    'event_uid': None,
                    'summary': 'Summary',
                    'description': 'Description',
                    'start': self._start,
                    'end': self._end,
                    'deleted': False,
                    'created': datetime.now(),
                    'updated': datetime.now(),
                    'attendees': None,
                }
            )
        events = [event]
        if test_case == CalendarAvailabilityTestCase.DUPLICATED_EVENTS_BY_UID:
            events.append(event)

        if test_case == CalendarAvailabilityTestCase.DUPLICATED_EVENTS_BY_ID:
            events.clear()
            event.event_id = '1'
            event.event_uid = None
            events.append(event)
            events.append(event)
        return CalendarEventsProtocol(calendar_events=events)

    @staticmethod
    def _get_deleted_calendars_protocol(test_case, calendar):
        deleted_calendars = []

        if (
            test_case
            == CalendarAvailabilityTestCase.ALL_EVENTS_DELETED_AND_CALENDAR_TOO
        ):
            calendar['calendar_deleted'] = True
            deleted_calendars.append(calendar)
        return DeletedCalendarsProtocol(calendars=deleted_calendars)

    @pytest.mark.parametrize(
        'test_case',
        [
            CalendarAvailabilityTestCase.NEW_AVAILABILITY_EVENT_ADDED_SYNC_FLOW,
            CalendarAvailabilityTestCase.EXISTING_AVAILABILITY_EVENT_CHANGED_SYNC_FLOW,
            CalendarAvailabilityTestCase.NEW_AVAILABILITY_EVENT_ADDED_WEBHOOK_FLOW,
            CalendarAvailabilityTestCase.EXISTING_AVAILABILITY_EVENT_CHANGED_WEBHOOK_FLOW,
            CalendarAvailabilityTestCase.EXISTING_AVAILABILITY_EVENT_REMOVED,
            CalendarAvailabilityTestCase.INCOMING_EVENTS_NOT_MATCHING,
            CalendarAvailabilityTestCase.ALL_EVENTS_DELETED_BUT_CALENDAR_IS_NOT,
            CalendarAvailabilityTestCase.ALL_EVENTS_DELETED_AND_CALENDAR_TOO,
            # https://asq.atlassian.net/browse/WM-2856
            CalendarAvailabilityTestCase.DUPLICATED_EVENTS_BY_UID,
            CalendarAvailabilityTestCase.DUPLICATED_EVENTS_BY_ID,
            CalendarAvailabilityTestCase.EVENT_START_EQUALS_EVENT_END,
        ],
    )
    async def test_calendar_to_availability_sync(
        self, db_protocol_rollback, test_case
    ):
        conn = db_protocol_rollback.connection

        # clean space_availability and account_space_calendar tables
        await truncate_table(conn, 'space_availability', is_cascade=True)

        # create test calendar records
        space_calendar_access = await conn.fetchrow(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            values(
                (select account_id from account limit 1),
                (select space_id from "space" limit 1),
                $1, $2, $3, now(), $4, 'google'
            )
            returning *;
            """,
            DUMMY_CALENDAR_PROFILE_ID,
            DUMMY_CALENDAR_ACCESS_TOKEN,
            DUMMY_CALENDAR_REFRESH_TOKEN,
            DUMMY_CALENDAR_PROVIDER_NAME,
        )
        assert space_calendar_access

        calendar = await conn.fetchrow(
            """
            insert into space_calendar(space_id, calendar_id, space_calendar_access_id, calendar_name)
            values(
                $1,
                $2,
                $3,
                'Test calendar'
            )
            returning *;
            """,
            space_calendar_access['space_id'],
            DUMMY_CALENDAR_ID,
            space_calendar_access['space_calendar_access_id'],
        )
        assert calendar
        calendar = dict(calendar)
        calendar['profile_id'] = space_calendar_access['profile_id']

        if test_case in (
            CalendarAvailabilityTestCase.EXISTING_AVAILABILITY_EVENT_REMOVED,
            CalendarAvailabilityTestCase.ALL_EVENTS_DELETED_BUT_CALENDAR_IS_NOT,
            CalendarAvailabilityTestCase.ALL_EVENTS_DELETED_AND_CALENDAR_TOO,
        ):
            # add space availability record which then will be removed by the component
            space_availability = await conn.execute(
                """
                insert into space_availability(space_id, slot_from, slot_to, is_opened, slot_name, slot_description)
                values($1, $2, $3, true, 'Summary', 'Description')
                returning *;
                """,
                calendar['space_id'],
                self._start,
                self._end,
            )
            assert space_availability

        only_new_events = test_case in (
            CalendarAvailabilityTestCase.NEW_AVAILABILITY_EVENT_ADDED_WEBHOOK_FLOW,
            CalendarAvailabilityTestCase.EXISTING_AVAILABILITY_EVENT_CHANGED_WEBHOOK_FLOW,
        )

        store = CalendarToAvailabilitySync(only_new_events=only_new_events)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        deleted_calendars_protocol = self._get_deleted_calendars_protocol(
            test_case, calendar
        )
        store.input(deleted_calendars_protocol)
        assert not store.is_active()

        calendar_events_protocol = self._get_calendar_events_protocol(
            test_case
        )
        store.input(calendar_events_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpacesAvailabilityProtocol)

        if test_case in (
            CalendarAvailabilityTestCase.NEW_AVAILABILITY_EVENT_ADDED_SYNC_FLOW,
            CalendarAvailabilityTestCase.EXISTING_AVAILABILITY_EVENT_CHANGED_SYNC_FLOW,
            CalendarAvailabilityTestCase.NEW_AVAILABILITY_EVENT_ADDED_WEBHOOK_FLOW,
            CalendarAvailabilityTestCase.EXISTING_AVAILABILITY_EVENT_REMOVED,
            CalendarAvailabilityTestCase.ALL_EVENTS_DELETED_BUT_CALENDAR_IS_NOT,
        ):
            assert result.spaces_availability
            space_availability = result.spaces_availability[0]
            assert space_availability.space_id == calendar['space_id']
            assert space_availability.slot_from == int(self._start.timestamp())
            assert space_availability.slot_to == int(self._end.timestamp())
            assert space_availability.is_opened == (
                test_case
                in [
                    CalendarAvailabilityTestCase.EXISTING_AVAILABILITY_EVENT_REMOVED,
                    CalendarAvailabilityTestCase.ALL_EVENTS_DELETED_BUT_CALENDAR_IS_NOT,
                ]
            )
            assert space_availability.slot_name == 'Summary'
            assert space_availability.slot_description == 'Description'

        if test_case in (
            CalendarAvailabilityTestCase.INCOMING_EVENTS_NOT_MATCHING,
            CalendarAvailabilityTestCase.ALL_EVENTS_DELETED_AND_CALENDAR_TOO,
            CalendarAvailabilityTestCase.EXISTING_AVAILABILITY_EVENT_CHANGED_WEBHOOK_FLOW,
            CalendarAvailabilityTestCase.EVENT_START_EQUALS_EVENT_END,
        ):
            assert not result.spaces_availability


@pytest.mark.asyncio
class TestAvailabilityToMultipleCalendars:
    @staticmethod
    async def _create_calendars(conn, test_case, space_ids):
        calendars = []

        if (
            test_case
            == CalendarAvailabilityTestCase.TWO_SLOTS_CLOSED_BUT_ONE_CALENDAR_IS_NOT_SYNCHRONIZED
        ):
            space_ids = [space_ids[0]]

        if test_case not in (CalendarAvailabilityTestCase.NO_CALENDARS,):
            # create calendar relations for each of the spaces
            for i, space_id in enumerate(space_ids, start=1):
                space_calendar_access = await conn.fetchrow(
                    """
                    insert into space_calendar_access(
                        account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                        provider_service
                    )
                    values(
                        (select account_id from account limit 1),
                        $1, $2, $3, $4, now(), $5, 'google'
                    )
                    returning *;
                    """,
                    space_id,
                    DUMMY_CALENDAR_PROFILE_ID,
                    DUMMY_CALENDAR_ACCESS_TOKEN,
                    DUMMY_CALENDAR_REFRESH_TOKEN,
                    DUMMY_CALENDAR_PROVIDER_NAME,
                )
                assert space_calendar_access

                calendar = await conn.fetchrow(
                    """
                    insert into space_calendar(space_id, calendar_id, space_calendar_access_id, calendar_name)
                    values(
                        $1,
                        $2,
                        $3,
                        'Test calendar'
                    )
                    returning *;
                    """,
                    space_calendar_access['space_id'],
                    DUMMY_CALENDAR_ID + str(i),
                    space_calendar_access['space_calendar_access_id'],
                )
                assert calendar
                calendar = dict(calendar)
                calendar['profile_id'] = space_calendar_access['profile_id']
                calendar['calendar_deleted'] = calendar['is_deleted']
                calendars.append(calendar)
        return calendars

    @staticmethod
    async def _get_spaces_availability_protocol(test_case, space_ids):
        spaces_availability = []

        if test_case in (
            CalendarAvailabilityTestCase.ONLY_ONE_SLOT_FROM_ONE_SPACE,
        ):
            space_ids = [space_ids[0]]

        if test_case not in (CalendarAvailabilityTestCase.NO_AVAILABILITY,):
            # create two availability records (one for each space)
            for i, space_id in enumerate(space_ids, start=1):
                is_opened = False
                if test_case == CalendarAvailabilityTestCase.ONLY_OPENED_SLOTS:
                    is_opened = True
                elif test_case == CalendarAvailabilityTestCase.MIXED_SLOTS:
                    is_opened = i == 1
                _event = {
                    'space_availability_id': i + 1,
                    'space_id': space_id,
                    'slot_from': datetime.now().replace(
                        hour=12, minute=0, second=0
                    ),
                    'slot_to': datetime.now().replace(
                        hour=13, minute=0, second=0
                    ),
                    'is_opened': is_opened,
                    'calendar_event_uid': str(i + 1),
                    'calendar_id': DUMMY_CALENDAR_ID + str(i),
                }
                space_availability = SpaceAvailability(**_event)
                spaces_availability.append(space_availability)
        return SpacesAvailabilityProtocol(
            spaces_availability=spaces_availability
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            CalendarAvailabilityTestCase.NO_CALENDARS,
            CalendarAvailabilityTestCase.NO_AVAILABILITY,
            CalendarAvailabilityTestCase.NO_CLIENTS,
            CalendarAvailabilityTestCase.ONLY_OPENED_SLOTS,
            CalendarAvailabilityTestCase.ONLY_CLOSED_SLOTS,
            CalendarAvailabilityTestCase.MIXED_SLOTS,
            CalendarAvailabilityTestCase.ONLY_ONE_SLOT_FROM_ONE_SPACE,
            CalendarAvailabilityTestCase.TWO_SLOTS_CLOSED_BUT_ONE_CALENDAR_IS_NOT_SYNCHRONIZED,
            CalendarAvailabilityTestCase.ONE_CLIENT_NOT_FOUND,
        ],
    )
    async def test_availability_to_multiple_calendars(
        self,
        db_protocol_rollback,
        test_case,
        account_protocol,
        mocked_calendar_client,
    ):
        conn = db_protocol_rollback.connection

        # clean space_availability table
        await truncate_table(conn, 'space_availability', is_cascade=True)

        # get two random spaces
        spaces = await conn.fetch(
            """
            select * from "space" order by random() limit 2;
            """
        )
        assert spaces
        space_ids = [space['space_id'] for space in spaces]
        assert space_ids

        calendars = await self._create_calendars(conn, test_case, space_ids)

        store = AvailabilityToMultipleCalendars()

        calendar_clients_protocol = CalendarClientsProtocol(
            clients=[
                MultipleCalendarClientsModel.model_validate(
                    {
                        'client': mocked_calendar_client,
                        'calendar_id': DUMMY_CALENDAR_ID + str(i),
                    }
                )
                for i in range(1, 3)
            ]
            if test_case != CalendarAvailabilityTestCase.NO_CLIENTS
            else []
        )
        if test_case == CalendarAvailabilityTestCase.ONE_CLIENT_NOT_FOUND:
            calendar_clients_protocol.clients[
                0
            ].calendar_id = f'{DUMMY_CALENDAR_ID}10'
        store.input(calendar_clients_protocol)
        assert not store.is_active()

        calendars_protocol = CalendarsProtocol(
            calendars=[
                CalendarModel.model_validate(calendar)
                for calendar in calendars
            ]
        )
        store.input(calendars_protocol)
        assert not store.is_active()

        spaces_availability_protocol = (
            await self._get_spaces_availability_protocol(test_case, space_ids)
        )
        store.input(spaces_availability_protocol)
        assert store.is_active()
        space_availability_ids = [
            availability.space_availability_id
            for availability in spaces_availability_protocol.spaces_availability
        ]

        result = await store.output()
        assert isinstance(result, CalendarEventsProtocol)

        if test_case in (
            CalendarAvailabilityTestCase.NO_CALENDARS,
            CalendarAvailabilityTestCase.NO_AVAILABILITY,
            CalendarAvailabilityTestCase.ONLY_OPENED_SLOTS,
        ):
            assert not result.calendar_events
        elif test_case == CalendarAvailabilityTestCase.ONLY_CLOSED_SLOTS:
            assert len(result.calendar_events) == len(
                spaces_availability_protocol.spaces_availability
            )

            availability_id_slots_map = {
                availability.space_availability_id: {
                    'start': availability.slot_from,
                    'end': availability.slot_to,
                }
                for availability in spaces_availability_protocol.spaces_availability
            }
            for event in result.calendar_events:
                assert int(event.event_uid) in space_availability_ids
                assert (
                    int(event.start.timestamp())
                    == availability_id_slots_map[int(event.event_uid)]['start']
                )
                assert (
                    int(event.end.timestamp())
                    == availability_id_slots_map[int(event.event_uid)]['end']
                )
        elif test_case in (
            CalendarAvailabilityTestCase.MIXED_SLOTS,
            CalendarAvailabilityTestCase.TWO_SLOTS_CLOSED_BUT_ONE_CALENDAR_IS_NOT_SYNCHRONIZED,
            CalendarAvailabilityTestCase.ONE_CLIENT_NOT_FOUND,
        ):
            assert len(result.calendar_events) != len(
                spaces_availability_protocol.spaces_availability
            )
            assert len(result.calendar_events) == 1
        elif (
            test_case
            == CalendarAvailabilityTestCase.ONLY_ONE_SLOT_FROM_ONE_SPACE
        ):
            assert len(result.calendar_events) == len(
                spaces_availability_protocol.spaces_availability
            )
            assert len(result.calendar_events) == 1


class NotificationEventsTestCase(enum.Enum):
    HAS_NO_CALENDARS = enum.auto()
    HAS_NO_CLIENTS = enum.auto()
    EVENTS_FOR_TWO_CALENDARS = enum.auto()
    EVENTS_FOR_ONE_CALENDAR_OTHER_HAS_NO_CLIENT = enum.auto()
    DO_NOT_RAISE_ERROR = enum.auto()


@pytest.mark.asyncio
class TestNotificationEvents:
    @staticmethod
    async def _get_calendars_protocol(conn, account_id, test_case):
        if test_case == NotificationEventsTestCase.HAS_NO_CALENDARS:
            return CalendarsProtocol(calendars=[])

        calendars = []

        space_calendar_access = await conn.fetch(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            values(
                $1, (select space_id from "space" order by random() limit 1),
                $2, $3, $4, now(), $5, 'google'
            ),
            (
                $1, (select space_id from "space" order by random() limit 1),
                $2, $3, $4, now(), $5, 'google'
            )
            returning *;
            """,
            account_id,
            DUMMY_CALENDAR_PROFILE_ID,
            DUMMY_CALENDAR_ACCESS_TOKEN,
            DUMMY_CALENDAR_REFRESH_TOKEN,
            DUMMY_CALENDAR_PROVIDER_NAME,
        )
        assert space_calendar_access

        for i, access in enumerate(space_calendar_access, start=1):
            calendar = await conn.fetchrow(
                """
                insert into space_calendar(
                    space_id, calendar_id, space_calendar_access_id, calendar_name
                )
                values(
                    $1, $2, $3, 'Test calendar'
                )
                returning   *;
                """,
                access['space_id'],
                DUMMY_CALENDAR_ID + str(i),
                access['space_calendar_access_id'],
            )
            assert calendar
            calendar = dict(calendar)
            calendar['profile_id'] = access['profile_id']
            calendar['calendar_deleted'] = calendar['is_deleted']
            calendars.append(CalendarModel(**calendar))

        if (
            test_case
            == NotificationEventsTestCase.EVENTS_FOR_ONE_CALENDAR_OTHER_HAS_NO_CLIENT
        ):
            calendars[1].calendar_id = DUMMY_CALENDAR_ID
        return CalendarsProtocol(calendars=calendars)

    @pytest.mark.parametrize(
        'test_case',
        [
            NotificationEventsTestCase.HAS_NO_CALENDARS,
            NotificationEventsTestCase.HAS_NO_CLIENTS,
            NotificationEventsTestCase.EVENTS_FOR_TWO_CALENDARS,
            NotificationEventsTestCase.EVENTS_FOR_ONE_CALENDAR_OTHER_HAS_NO_CLIENT,
            NotificationEventsTestCase.DO_NOT_RAISE_ERROR,
        ],
    )
    async def test_notification_events(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        mocked_calendar_client,  # conftest fixture
        corrupted_calendar_client,  # conftest fixture
        account_protocol,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        account_id = account_protocol.account.account_id

        await truncate_table(conn, 'space_calendar_access', is_cascade=True)

        store = NotificationEvents()

        calendar_clients_protocol = CalendarClientsProtocol(
            clients=[
                MultipleCalendarClientsModel.model_validate(
                    {
                        'client': corrupted_calendar_client
                        if test_case
                        == NotificationEventsTestCase.DO_NOT_RAISE_ERROR
                        else mocked_calendar_client,
                        'calendar_id': DUMMY_CALENDAR_ID + str(i),
                    }
                )
                for i in range(1, 3)
            ]
            if test_case != NotificationEventsTestCase.HAS_NO_CLIENTS
            else []
        )
        store.input(calendar_clients_protocol)
        assert not store.is_active()

        calendars_protocol = await self._get_calendars_protocol(
            conn, account_id, test_case
        )
        store.input(calendars_protocol)
        assert not store.is_active()

        extracted_notification_details_protocol = ExtractedNotificationDetailsProtocol(
            notification_details=CalendarNotificationDetailsModel.model_validate(
                {
                    'notification': {
                        'type': CalendarNotificationType.CHANGE,
                        'changes_since': datetime.now(),
                    },
                    'channel': {
                        'channel_id': DUMMY_CALENDAR_ID,
                        'callback_url': f'https://backend.dev.asq.global/api/calendar/notification/{account_id}/',
                        'filters': {},
                        'scheduling_conversations': {},
                    },
                },
            )
        )
        store.input(extracted_notification_details_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CalendarEventsProtocol)
        assert bool(result.calendar_events) == (
            test_case
            in (
                NotificationEventsTestCase.EVENTS_FOR_TWO_CALENDARS,
                NotificationEventsTestCase.EVENTS_FOR_ONE_CALENDAR_OTHER_HAS_NO_CLIENT,
            )
        )

        if test_case == NotificationEventsTestCase.EVENTS_FOR_TWO_CALENDARS:
            assert (
                len(result.calendar_events)
                == len(calendars_protocol.calendars) * 3
            )
        elif (
            test_case
            == NotificationEventsTestCase.EVENTS_FOR_ONE_CALENDAR_OTHER_HAS_NO_CLIENT
        ):
            assert (
                len(result.calendar_events)
                == (len(calendars_protocol.calendars) - 1) * 3
            )


@pytest.mark.asyncio
class TestCalendarEventsByCalendarId:
    @pytest.mark.parametrize(
        'test_case',
        [
            'EVENTS_FOR_SPECIFIC_CALENDAR',
            'NO_CALENDAR_ID_FOR_THE_SPECIFIC_CALENDAR_EVENTS',
        ],
    )
    async def test_calendar_events_by_calendar_id(
        self, test_case, mocked_calendar_client
    ):
        store = CalendarEventsByCalendarId()

        calendar_client_protocol = CalendarClientProtocol(
            client=mocked_calendar_client
        )
        store.input(calendar_client_protocol)
        assert not store.is_active()

        calendar_protocol = CalendarProtocol(calendar=DUMMY_CALENDAR)
        store.input(calendar_protocol)
        assert not store.is_active()

        extracted_calendar_request_fields_protocol = (
            ExtractedCalendarRequestFieldsProtocol(
                calendar_request_fields=CalendarRequestFields.model_validate(
                    {
                        'calendar_id': DUMMY_CALENDAR_ID
                        if test_case == 'EVENTS_FOR_SPECIFIC_CALENDAR'
                        else None
                    },
                )
            )
        )
        store.input(extracted_calendar_request_fields_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CalendarEventsProtocol)
        assert bool(result.calendar_events) == (
            test_case == 'EVENTS_FOR_SPECIFIC_CALENDAR'
        )


class CalendarTokensTestCase(enum.Enum):
    ACCOUNT_PROTOCOL_AND_HAS_TOKENS = enum.auto()
    ACCOUNT_PROTOCOL_AND_HAS_NO_TOKENS = enum.auto()
    BOOKING_PROTOCOL_AND_HAS_TOKENS = enum.auto()
    BOOKING_PROTOCOL_AND_HAS_NO_TOKENS = enum.auto()
    EMPTY_BOOKING_PROTOCOL = enum.auto()


class CreatedAuthCodeLinkTestCase(enum.Enum):
    HAPPY_PATH = enum.auto()
    PROVIDER_IS_NONE = enum.auto()
    SPACE_NOT_FOUND = enum.auto()


@pytest.mark.asyncio
class TestCreatedAuthCodeLink:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                CreatedAuthCodeLinkTestCase.HAPPY_PATH,
                not_raises(Exception),
            ),
            (
                CreatedAuthCodeLinkTestCase.PROVIDER_IS_NONE,
                pytest.raises(RecordCreatingError),
            ),
            (
                CreatedAuthCodeLinkTestCase.SPACE_NOT_FOUND,
                pytest.raises(RecordCreatingError),
            ),
        ],
    )
    async def test_created_auth_code_link(
        self,
        mocked_calendar_client,  # conftest fixture
        test_case,
        expected_error,
        get_vendor,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        store = CreatedAuthCodeLink()

        calendar_client_protocol = CalendarClientProtocol(
            client=mocked_calendar_client
        )
        store.input(calendar_client_protocol)
        assert not store.is_active()

        # get any of the vendor's spaces
        space = (
            await conn.fetchrow(
                """
            select  s.*
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            where   a.account_id = $1
            order   by random()
            limit   1;
            """,
                get_vendor.account_id,
            )
            if test_case != CreatedAuthCodeLinkTestCase.SPACE_NOT_FOUND
            else None
        )
        space_id = (
            space['space_id']
            if test_case != CreatedAuthCodeLinkTestCase.SPACE_NOT_FOUND
            else 999999
        )

        space_protocol = SpaceProtocol(
            space=SpaceModel(**space) if space else None
        )
        store.input(space_protocol)
        assert not store.is_active()

        extracted_calendar_request_fields_protocol = (
            ExtractedCalendarRequestFieldsProtocol(
                calendar_request_fields=CalendarRequestFields.model_validate(
                    {
                        'auth_code': None,
                        'space_id': space_id,
                        'provider_name': CalendarProviderType.GOOGLE.value
                        if test_case
                        != CreatedAuthCodeLinkTestCase.PROVIDER_IS_NONE
                        else None,
                    }
                )
            )
        )
        store.input(extracted_calendar_request_fields_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, AuthCodeLinkProtocol)
            assert result.auth_code_link
            link = result.auth_code_link
            parsed_link = urlparse(link)
            url_parameters = parse_qs(parsed_link.query)

            # check the auth link structure
            static_redirect_url = (
                f'{settings.SITE_URL}{settings.CALENDAR_AUTH_REDIRECT_URL}'
            )
            generated_state_token = jwt.encode(
                {
                    'provider_name': DUMMY_CALENDAR_PROVIDER_NAME,
                    'space_id': space_id,
                    'venue_id': space['venue_id'],
                },
                settings.CALENDAR_STATE_SECRET,
            )

            assert (
                url_parameters['provider_name'][0]
                == DUMMY_CALENDAR_PROVIDER_NAME
            )
            assert url_parameters['avoid_linking'][0] == 'False'
            assert url_parameters['scope'][0] == 'read_write'
            assert url_parameters['redirect_uri'][0] == static_redirect_url
            assert url_parameters['state'][0] == generated_state_token


class CreatedCalendarTestCase(enum.Enum):
    # tests for CreatedCalendar
    ALREADY_HAS_CALENDAR_FOR_THIS_SPACE = enum.auto()
    ALREADY_HAS_CALENDAR_FOR_THIS_SPACE_BUT_ANOTHER_PROVIDER = enum.auto()
    HAS_NO_ACTIVE_CALENDARS = enum.auto()
    HAS_NO_PROVIDER_NAME_IN_TOKEN = enum.auto()
    HAS_NO_STATE_TOKEN = enum.auto()
    NEW_CALENDAR_CREATED = enum.auto()
    ON_CONFLICT_TEST = enum.auto()
    # tests for CreatedAccountSpaceCalendar
    SYNC_WITH_EXISTING_CALENDAR = enum.auto()
    NO_SPACE_ID = enum.auto()
    NO_CALENDAR_ID = enum.auto()


@pytest.mark.asyncio
class TestCreatedCalendar:
    @staticmethod
    async def _get_calendars_protocol(
        conn,
        test_case,
        account_id,
        space_id,
        account_email,
        space_name,
        provider_name,
    ):
        calendar = DUMMY_CALENDAR.copy()
        calendar['account_id'] = account_id
        calendar['space_id'] = space_id
        calendar['profile_name'] = account_email
        calendar['calendar_name'] = space_name
        calendar['provider_name'] = provider_name

        if (
            test_case
            == CreatedCalendarTestCase.ALREADY_HAS_CALENDAR_FOR_THIS_SPACE_BUT_ANOTHER_PROVIDER
        ):
            another_calendar = calendar.copy()
            calendar['provider_name'] = CalendarProviderType.OUTLOOK.value
            return CalendarsProtocol(calendars=[calendar, another_calendar])

        if test_case == CreatedCalendarTestCase.HAS_NO_ACTIVE_CALENDARS:
            calendar['calendar_deleted'] = True

        if test_case == CreatedCalendarTestCase.NEW_CALENDAR_CREATED:
            calendar.pop('account_id')
            calendar.pop('space_id')
            calendar.pop('calendar_name')
        return CalendarsProtocol(calendars=[calendar])

    @staticmethod
    async def _get_space_protocol(conn, space_id):
        # get user's space
        space = await conn.fetchrow(
            """
            select  s.*
            from    "space" s
            where   s.space_id = $1;
            """,
            space_id,
        )
        return SpaceProtocol(space=SpaceModel(**space))

    @staticmethod
    def _get_extracted_calendar_request_fields_protocol(
        test_case, provider_name
    ):
        fields = {
            'state_token': jwt.encode(
                {'provider_name': provider_name},
                settings.CALENDAR_STATE_SECRET,
            )
        }

        if test_case == CreatedCalendarTestCase.HAS_NO_PROVIDER_NAME_IN_TOKEN:
            fields['state_token'] = jwt.encode(
                {}, settings.CALENDAR_STATE_SECRET
            )
        elif test_case == CreatedCalendarTestCase.HAS_NO_STATE_TOKEN:
            fields.pop('state_token', None)
        return ExtractedCalendarRequestFieldsProtocol(
            calendar_request_fields=CalendarRequestFields.model_validate(
                fields
            )
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                CreatedCalendarTestCase.ALREADY_HAS_CALENDAR_FOR_THIS_SPACE,
                not_raises(Exception),
            ),
            (
                CreatedCalendarTestCase.ALREADY_HAS_CALENDAR_FOR_THIS_SPACE_BUT_ANOTHER_PROVIDER,
                not_raises(Exception),
            ),
            (
                CreatedCalendarTestCase.HAS_NO_ACTIVE_CALENDARS,
                pytest.raises(RecordCreatingError),
            ),
            (
                CreatedCalendarTestCase.HAS_NO_PROVIDER_NAME_IN_TOKEN,
                pytest.raises(RecordCreatingError),
            ),
            (
                CreatedCalendarTestCase.HAS_NO_STATE_TOKEN,
                pytest.raises(RecordCreatingError),
            ),
            (
                CreatedCalendarTestCase.NEW_CALENDAR_CREATED,
                not_raises(Exception),
            ),
            (
                CreatedCalendarTestCase.ON_CONFLICT_TEST,
                not_raises(Exception),
            ),
        ],
    )
    async def test_created_calendar(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
        mocked_calendar_client,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        # get user with space
        account = await conn.fetchrow(
            """
            select  a.*, s.space_id, s.space_name
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    venue v on o.organisation_id = v.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            where   r.role_type = 'OWNER'::roletype
            order by random()
            limit   1;
            """
        )
        assert account
        account_id = account['account_id']
        DUMMY_CALENDAR['account_id'] = account_id
        account_email = account['email']
        DUMMY_CALENDAR['profile_name'] = account_email
        space_id = account['space_id']
        DUMMY_CALENDAR['space_id'] = space_id
        space_name = account['space_name']
        DUMMY_CALENDAR['calendar_name'] = space_name
        provider_name = CalendarProviderType.GOOGLE.value

        req['account'] = AccountModel(**account)

        store = CreatedCalendar(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        calendar_client_protocol = CalendarClientProtocol(
            client=mocked_calendar_client
        )
        store.input(calendar_client_protocol)
        assert not store.is_active()

        calendars_protocol = await self._get_calendars_protocol(
            conn=conn,
            test_case=test_case,
            account_id=account_id,
            space_id=space_id,
            account_email=account_email,
            space_name=space_name,
            provider_name=provider_name,
        )
        store.input(calendars_protocol)
        assert not store.is_active()

        space_protocol = await self._get_space_protocol(conn, space_id)
        store.input(space_protocol)
        assert not store.is_active()
        space_id = space_protocol.space.space_id

        # create access tokens for the user
        access = await conn.fetchrow(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            select $1, $2, $3, $4, $5, now(), $6, 'google'
            returning *;
            """,
            account_id,
            space_id,
            DUMMY_CALENDAR_PROFILE_ID,
            DUMMY_CALENDAR_ACCESS_TOKEN,
            DUMMY_CALENDAR_REFRESH_TOKEN,
            DUMMY_CALENDAR_PROVIDER_NAME,
        )
        assert access

        extracted_calendar_request_fields_protocol = (
            self._get_extracted_calendar_request_fields_protocol(
                test_case, provider_name
            )
        )
        store.input(extracted_calendar_request_fields_protocol)
        assert store.is_active()

        if test_case == CreatedCalendarTestCase.ON_CONFLICT_TEST:
            # insert calendar record with the same unique index
            await conn.execute(
                """
                insert into space_calendar(space_id, calendar_id, space_calendar_access_id, calendar_name)
                select  $1, $2, $3, 'Test calendar';
                """,
                space_id,
                DUMMY_CALENDAR_ID,
                access['space_calendar_access_id'],
            )

        with expected_error:
            result = await store.output()
            assert isinstance(result, CalendarProtocol)

            assert result.calendar.calendar_id == DUMMY_CALENDAR_ID
            assert result.calendar.account_id == account_id
            assert result.calendar.space_id == space_id
            assert result.calendar.calendar_name == f'#WM - {space_name}'
            assert result.calendar.is_new
            assert (
                result.calendar.provider_name == DUMMY_CALENDAR_PROVIDER_NAME
            )

            if test_case in (
                CreatedCalendarTestCase.ALREADY_HAS_CALENDAR_FOR_THIS_SPACE,
                CreatedCalendarTestCase.ALREADY_HAS_CALENDAR_FOR_THIS_SPACE_BUT_ANOTHER_PROVIDER,
                CreatedCalendarTestCase.NEW_CALENDAR_CREATED,
                CreatedCalendarTestCase.ON_CONFLICT_TEST,
            ):
                assert result.calendar.is_synchronized

                calendar_record = await conn.fetchrow(
                    """
                    select  sc.*
                    from    space_calendar sc
                    join    space_calendar_access sca on sc.space_calendar_access_id = sca.space_calendar_access_id
                    where   sca.account_id = $1 and sca.space_id = $2;
                    """,
                    account_id,
                    space_id,
                )
                assert calendar_record

                assert (
                    result.calendar.calendar_name
                    == calendar_record['calendar_name']
                    == f'#WM - {space_name}'
                )
                assert (
                    result.calendar.calendar_id
                    == calendar_record['calendar_id']
                    == DUMMY_CALENDAR_ID
                )


@pytest.mark.asyncio
class TestCreatedAccountSpaceCalendar:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                CreatedCalendarTestCase.SYNC_WITH_EXISTING_CALENDAR,
                not_raises(Exception),
            ),
            (
                CreatedCalendarTestCase.NO_SPACE_ID,
                pytest.raises(RecordCreatingError),
            ),
            (
                CreatedCalendarTestCase.NO_CALENDAR_ID,
                pytest.raises(RecordCreatingError),
            ),
        ],
    )
    async def test_created_account_space_calendar(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        # get user with space
        account = await conn.fetchrow(
            """
            select  a.*, s.space_id, s.space_name
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    venue v on o.organisation_id = v.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            where   r.role_type = 'OWNER'::roletype
            order by random()
            limit   1;
            """
        )
        assert account
        account_id = account['account_id']
        DUMMY_CALENDAR['account_id'] = account_id
        account_email = account['email']
        DUMMY_CALENDAR['profile_name'] = account_email
        space_id = account['space_id']
        DUMMY_CALENDAR['space_id'] = space_id
        space_name = account['space_name']
        DUMMY_CALENDAR['calendar_name'] = space_name

        req['account'] = AccountModel(**account)

        calendar = DUMMY_CALENDAR

        if test_case == CreatedCalendarTestCase.NO_CALENDAR_ID:
            calendar = None

        store = CreatedAccountSpaceCalendar(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        calendar_protocol = CalendarProtocol(calendar=calendar)
        store.input(calendar_protocol)
        assert not store.is_active()

        extracted_calendar_request_fields_protocol = (
            ExtractedCalendarRequestFieldsProtocol(
                calendar_request_fields=CalendarRequestFields.model_validate(
                    {
                        'space_id': space_id
                        if test_case != CreatedCalendarTestCase.NO_SPACE_ID
                        else None,
                    }
                )
            )
        )
        store.input(extracted_calendar_request_fields_protocol)
        assert store.is_active()

        # create access tokens for the user
        access = await conn.fetchrow(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            select $1, $2, $3, $4, $5, now(), $6, 'google'
            returning *;
            """,
            account_id,
            space_id,
            DUMMY_CALENDAR_PROFILE_ID,
            DUMMY_CALENDAR_ACCESS_TOKEN,
            DUMMY_CALENDAR_REFRESH_TOKEN,
            DUMMY_CALENDAR_PROVIDER_NAME,
        )
        assert access

        with expected_error:
            result = await store.output()
            assert isinstance(result, CalendarProtocol)

            assert result.calendar.calendar_id == DUMMY_CALENDAR_ID
            assert result.calendar.account_id == account_id
            assert result.calendar.space_id == space_id
            assert result.calendar.calendar_name == space_name
            assert (
                result.calendar.provider_name == DUMMY_CALENDAR_PROVIDER_NAME
            )
            assert result.calendar.is_synchronized
            assert not result.calendar.is_new


class CreatedCalendarEventTestCase(enum.Enum):
    HAS_NO_SYNCHRONIZED_CALENDAR = enum.auto()
    HAS_NO_BOOKING = enum.auto()
    HAS_NO_BOOKINGS = enum.auto()
    HAS_NO_SPACE_AVAILABILITY = enum.auto()
    HAS_ONE_BOOKING = enum.auto()
    HAS_MULTIPLE_BOOKINGS = enum.auto()
    HAS_ONE_AVAILABILITY = enum.auto()


@pytest.mark.asyncio
class TestCreatedCalendarAvailability:
    @staticmethod
    async def _get_calendar_protocol(conn, test_case):
        if (
            test_case
            == CreatedCalendarEventTestCase.HAS_NO_SYNCHRONIZED_CALENDAR
        ):
            return CalendarProtocol(calendar=None)

        # create user calendar
        access = await conn.fetchrow(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            values(
                (select account_id from account order by random() limit 1),
                (
                    select  s.space_id
                    from    "space" s
                    join    space_availability sa on s.space_id = sa.space_id
                    order by random()
                    limit   1
                ),
                $1, $2, $3, now(), $4, 'google'
            )
            returning *;
            """,
            DUMMY_CALENDAR_PROFILE_ID,
            DUMMY_CALENDAR_ACCESS_TOKEN,
            DUMMY_CALENDAR_REFRESH_TOKEN,
            DUMMY_CALENDAR_PROVIDER_NAME,
        )
        assert access

        calendar = await conn.fetchrow(
            """
                insert into space_calendar(space_id, calendar_id, space_calendar_access_id, calendar_name)
                select $1, $2, $3, 'Test calendar'
                returning *;
                """,
            access['space_id'],
            DUMMY_CALENDAR_ID,
            access['space_calendar_access_id'],
        )
        calendar = dict(calendar)
        calendar['calendar_deleted'] = calendar['is_deleted']
        calendar['profile_id'] = access['profile_id']
        return CalendarProtocol(
            calendar=CalendarModel.model_validate(calendar)
        )

    @staticmethod
    async def _get_spaces_availability_protocol(conn, test_case, space_id):
        if test_case in (
            CreatedCalendarEventTestCase.HAS_NO_SYNCHRONIZED_CALENDAR,
            CreatedCalendarEventTestCase.HAS_NO_SPACE_AVAILABILITY,
        ):
            return SpacesAvailabilityProtocol(spaces_availability=[])

        # get space availability records
        space_availability = await conn.fetch(
            """
                select  sa.*
                from    space_availability sa
                join    "space" s on sa.space_id = s.space_id
                where   s.space_id = $1;
                """,
            space_id,
        )
        assert space_availability
        return SpacesAvailabilityProtocol(
            spaces_availability=[
                SpaceAvailability(**event) for event in space_availability
            ]
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            CreatedCalendarEventTestCase.HAS_NO_SYNCHRONIZED_CALENDAR,
            CreatedCalendarEventTestCase.HAS_NO_SPACE_AVAILABILITY,
            CreatedCalendarEventTestCase.HAS_ONE_AVAILABILITY,
        ],
    )
    async def test_created_calendar_availability(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        account_protocol,  # conftest fixture
        mocked_calendar_client,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = account_protocol.account

        store = CreatedCalendarAvailability(request=req)

        calendar_client_protocol = CalendarClientProtocol(
            client=mocked_calendar_client
        )
        store.input(calendar_client_protocol)
        assert not store.is_active()

        calendar_protocol = await self._get_calendar_protocol(conn, test_case)
        store.input(calendar_protocol)
        assert not store.is_active()
        space_id = (
            calendar_protocol.calendar.space_id
            if calendar_protocol.calendar
            else None
        )

        spaces_availability_protocol = (
            await self._get_spaces_availability_protocol(
                conn, test_case, space_id
            )
        )
        store.input(spaces_availability_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CalendarEventsProtocol)

        if test_case in (
            CreatedCalendarEventTestCase.HAS_NO_SYNCHRONIZED_CALENDAR,
            CreatedCalendarEventTestCase.HAS_NO_SPACE_AVAILABILITY,
        ):
            assert not result.calendar_events
        else:
            assert result.calendar_events
            assert len(result.calendar_events) == len(
                spaces_availability_protocol.spaces_availability
            )

            for result in result.calendar_events:  # noqa: B020
                assert result.calendar_id == DUMMY_CALENDAR_ID
                assert int(result.event_id) in [
                    availability.space_availability_id
                    for availability in spaces_availability_protocol.spaces_availability
                ]
                assert not result.event_uid


@pytest.mark.asyncio
class TestCreatedCalendarBookings:
    @staticmethod
    async def _get_calendar_protocol(conn, test_case):
        if (
            test_case
            == CreatedCalendarEventTestCase.HAS_NO_SYNCHRONIZED_CALENDAR
        ):
            return CalendarProtocol(calendar=None)

        # create user calendar
        access = await conn.fetchrow(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            values(
                (select account_id from account order by random() limit 1),
                (
                    select  s.space_id
                    from    "space" s
                    join    booking b on s.space_id = b.space_id
                    where   b.booking_status in ('PENDING', 'PAID', 'PASSED')
                    order by random()
                    limit   1
                ),
                $1, $2, $3, now(), $4, 'google'
            )
            returning *;
            """,
            DUMMY_CALENDAR_PROFILE_ID,
            DUMMY_CALENDAR_ACCESS_TOKEN,
            DUMMY_CALENDAR_REFRESH_TOKEN,
            DUMMY_CALENDAR_PROVIDER_NAME,
        )
        assert access

        calendar = await conn.fetchrow(
            """
                insert into space_calendar(space_id, calendar_id, space_calendar_access_id, calendar_name)
                select $1, $2, $3, 'Test calendar'
                returning *;
                """,
            access['space_id'],
            DUMMY_CALENDAR_ID,
            access['space_calendar_access_id'],
        )
        calendar = dict(calendar)
        calendar['calendar_deleted'] = calendar['is_deleted']
        calendar['profile_id'] = access['profile_id']
        return CalendarProtocol(
            calendar=CalendarModel.model_validate(calendar)
        )

    @staticmethod
    async def _get_booking_protocol(conn, test_case, space_id):
        if test_case in (
            CreatedCalendarEventTestCase.HAS_NO_BOOKING,
            CreatedCalendarEventTestCase.HAS_NO_SYNCHRONIZED_CALENDAR,
            CreatedCalendarEventTestCase.HAS_MULTIPLE_BOOKINGS,
        ):
            return BookingProtocol(booking=None)

        # get space booking
        booking = await conn.fetchrow(
            """
                select  b.*
                from    booking b
                join    "space" s on b.space_id = s.space_id
                where   s.space_id = $1
                and     b.booking_status in ('PENDING', 'PAID', 'PASSED');
                """,
            space_id,
        )
        assert booking
        return BookingProtocol(booking=BookingModel(**booking))

    @staticmethod
    async def _get_bookings_protocol(conn, test_case, space_id):
        if test_case in (
            CreatedCalendarEventTestCase.HAS_NO_BOOKINGS,
            CreatedCalendarEventTestCase.HAS_NO_SYNCHRONIZED_CALENDAR,
            CreatedCalendarEventTestCase.HAS_ONE_BOOKING,
        ):
            return BookingsProtocol(bookings=[])

        # get space bookings
        bookings = await conn.fetch(
            """
                    select  b.*
                    from    booking b
                    join    "space" s on b.space_id = s.space_id
                    where   s.space_id = $1
                    and     b.booking_status in ('PENDING', 'PAID', 'PASSED');
                    """,
            space_id,
        )
        assert bookings
        return BookingsProtocol(
            bookings=[BookingModel(**booking) for booking in bookings]
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                CreatedCalendarEventTestCase.HAS_NO_SYNCHRONIZED_CALENDAR,
                not_raises(Exception),
            ),
            (
                CreatedCalendarEventTestCase.HAS_NO_BOOKING,
                not_raises(Exception),
            ),
            (
                CreatedCalendarEventTestCase.HAS_NO_BOOKINGS,
                not_raises(Exception),
            ),
            (
                CreatedCalendarEventTestCase.HAS_ONE_BOOKING,
                not_raises(Exception),
            ),
            (
                CreatedCalendarEventTestCase.HAS_MULTIPLE_BOOKINGS,
                not_raises(Exception),
            ),
        ],
    )
    async def test_created_calendar_bookings(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
        account_protocol,  # conftest fixture
        mocked_calendar_client,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = account_protocol.account

        store = CreatedCalendarBookings(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        calendar_client_protocol = CalendarClientProtocol(
            client=mocked_calendar_client
        )
        store.input(calendar_client_protocol)
        assert not store.is_active()

        calendar_protocol = await self._get_calendar_protocol(conn, test_case)
        store.input(calendar_protocol)
        assert not store.is_active()
        space_id = (
            calendar_protocol.calendar.space_id
            if calendar_protocol.calendar
            else None
        )

        if test_case in (
            CreatedCalendarEventTestCase.HAS_NO_BOOKING,
            CreatedCalendarEventTestCase.HAS_ONE_BOOKING,
        ):
            booking_protocol = await self._get_booking_protocol(
                conn, test_case, space_id
            )
            store.input(booking_protocol)
            bookings = [booking_protocol.booking]
        else:
            bookings_protocol = await self._get_bookings_protocol(
                conn, test_case, space_id
            )
            store.input(bookings_protocol)
            bookings = bookings_protocol.bookings
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, CalendarEventsProtocol)

            if test_case in (
                CreatedCalendarEventTestCase.HAS_NO_SYNCHRONIZED_CALENDAR,
                CreatedCalendarEventTestCase.HAS_NO_BOOKING,
                CreatedCalendarEventTestCase.HAS_NO_BOOKINGS,
            ):
                assert not result.calendar_events
            else:
                assert result.calendar_events
                event = result.calendar_events[0]
                assert event.event_id == bookings[0].booking_hash
                assert not event.event_uid


@pytest.mark.asyncio
class TestCreatedCalendarNotificationChannel:
    async def test_created_calendar_notification_channel(
        self, get_vendor, mocked_calendar_client
    ):
        req = make_mocked_request('POST', '/')
        req['account'] = get_vendor

        store = CreatedCalendarNotificationChannel(request=req)

        calendar_client_protocol = CalendarClientProtocol(
            client=mocked_calendar_client
        )
        store.input(calendar_client_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CalendarNotificationProtocol)
        assert result.is_created


class DeletedCalendarBookingEventTestCase(enum.Enum):
    HAS_NO_BOOKING = enum.auto()
    HAS_NO_CALENDARS = enum.auto()
    HAS_NO_CLIENTS = enum.auto()
    NO_CLIENT_FOUND_FOR_CALENDAR = enum.auto()
    CHANGE_REQUEST_MODE = enum.auto()


@pytest.mark.asyncio
class TestDeletedCalendarBookingEvent:
    @staticmethod
    async def _get_booking_protocol(conn, test_case):
        if test_case == DeletedCalendarBookingEventTestCase.HAS_NO_BOOKING:
            return BookingProtocol(booking=None)

        # get any random booking
        booking = await conn.fetchrow(
            """
            select b.* from booking b order by random() limit 1;
            """
        )
        assert booking
        return BookingProtocol(booking=BookingModel(**booking))

    @staticmethod
    async def _get_calendars_protocol(conn, test_case):
        calendars = []

        if test_case == DeletedCalendarBookingEventTestCase.HAS_NO_CALENDARS:
            return CalendarsProtocol(calendars=calendars)

        calendar_access = await conn.fetch(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            values(
                (select account_id from account order by random() limit 1),
                (select space_id from "space" order by random() limit 1),
                $1, $2, $3, now(), $4, 'google'
            ),
            (
                (select account_id from account order by random() limit 1),
                (select space_id from "space" order by random() limit 1),
                $1, $2, $3, now(), $4, 'google'
            )
            returning *;
            """,
            DUMMY_CALENDAR_PROFILE_ID,
            DUMMY_CALENDAR_ACCESS_TOKEN,
            DUMMY_CALENDAR_REFRESH_TOKEN,
            DUMMY_CALENDAR_PROVIDER_NAME,
        )
        assert calendar_access

        for i, access in enumerate(calendar_access, start=1):
            calendar = await conn.fetchrow(
                """
                insert into space_calendar(space_id, calendar_id, space_calendar_access_id, calendar_name)
                select $1, $2, $3, 'Test calendar'
                returning *;
                """,
                access['space_id'],
                DUMMY_CALENDAR_ID + str(i),
                access['space_calendar_access_id'],
            )
            assert calendar
            calendar = dict(calendar)
            calendar['profile_id'] = access['profile_id']
            calendar['calendar_deleted'] = calendar['is_deleted']
            calendars.append(CalendarModel.model_validate(calendar))

        if (
            test_case
            == DeletedCalendarBookingEventTestCase.NO_CLIENT_FOUND_FOR_CALENDAR
        ):
            calendars[1].calendar_id = DUMMY_CALENDAR_ID
        return CalendarsProtocol(calendars=[])

    @pytest.mark.parametrize(
        'test_case',
        [
            DeletedCalendarBookingEventTestCase.HAS_NO_BOOKING,
            DeletedCalendarBookingEventTestCase.HAS_NO_CALENDARS,
            DeletedCalendarBookingEventTestCase.HAS_NO_CLIENTS,
            DeletedCalendarBookingEventTestCase.NO_CLIENT_FOUND_FOR_CALENDAR,
            DeletedCalendarBookingEventTestCase.CHANGE_REQUEST_MODE,
        ],
    )
    async def test_deleted_calendar_event(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_calendar_client,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = DeletedCalendarBookingEvent()

        calendar_clients_protocol = CalendarClientsProtocol(
            clients=[
                MultipleCalendarClientsModel.model_validate(
                    {
                        'client': mocked_calendar_client,
                        'calendar_id': DUMMY_CALENDAR_ID + str(i),
                    }
                )
                for i in range(1, 3)
            ]
            if test_case != DeletedCalendarBookingEventTestCase.HAS_NO_CLIENTS
            else []
        )
        store.input(calendar_clients_protocol)
        assert not store.is_active()

        calendars_protocol = await self._get_calendars_protocol(
            conn, test_case
        )
        store.input(calendars_protocol)
        assert not store.is_active()

        booking_protocol = await self._get_booking_protocol(conn, test_case)

        if (
            test_case
            == DeletedCalendarBookingEventTestCase.CHANGE_REQUEST_MODE
        ):
            booking_protocol.booking.origin_id = 1
        store.input(booking_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CalendarEventsProtocol)


@pytest.mark.asyncio
class TestDeletedCalendars:
    @staticmethod
    async def _get_calendars_protocol(calendars, has_deleted_calendars):
        for calendar in calendars:
            if has_deleted_calendars:
                calendar['calendar_deleted'] = True
        return CalendarsProtocol(calendars=calendars)

    @pytest.mark.parametrize(
        'has_deleted_calendars',
        [True, False],
    )
    async def test_deleted_calendars(
        self,
        db_protocol_rollback,  # conftest fixture
        has_deleted_calendars,
    ):
        conn = db_protocol_rollback.connection

        access = await conn.fetchrow(
            """
            with selected_account as (
                select * from account order by random() limit 1
            )
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            values(
                (select account_id from selected_account),
                (select space_id from "space" order by random() limit 1),
                $1, $2, $3, now(), $4, 'google'
            )
            returning *;
            """,
            DUMMY_CALENDAR_PROFILE_ID,
            DUMMY_CALENDAR_ACCESS_TOKEN,
            DUMMY_CALENDAR_REFRESH_TOKEN,
            DUMMY_CALENDAR_PROVIDER_NAME,
        )
        assert access

        calendar = await conn.fetchrow(
            """
            insert into space_calendar(space_id, calendar_id, space_calendar_access_id, calendar_name)
            select $1, $2, $3, 'Test calendar'
            returning *;
            """,
            access['space_id'],
            DUMMY_CALENDAR_ID,
            access['space_calendar_access_id'],
        )
        assert calendar
        calendar = dict(calendar)
        calendar['profile_id'] = access['profile_id']
        calendar['calendar_deleted'] = calendar['is_deleted']
        calendars = [calendar]
        store = DeletedCalendars()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        calendars_protocol = await self._get_calendars_protocol(
            calendars, has_deleted_calendars
        )
        store.input(calendars_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, DeletedCalendarsProtocol)

        assert bool(result.calendars) == has_deleted_calendars

        if has_deleted_calendars:
            for calendar in result.calendars:
                assert not calendar.is_synchronized
                assert calendar.calendar_deleted

            are_deleted = await conn.fetch(
                """
                select is_deleted from space_calendar;
                """
            )
            assert all(are_deleted)


@pytest.mark.asyncio
class TestSpaceCalendarBookings:
    @staticmethod
    async def _get_calendars_protocol(calendars, has_deleted_calendars):
        for calendar in calendars:
            if has_deleted_calendars:
                calendar['calendar_deleted'] = True
        return CalendarsProtocol(calendars=calendars)

    @pytest.mark.parametrize(
        'has_bookings',
        [True, False],
    )
    async def test_space_calendar_bookings(
        self,
        db_protocol_rollback,  # conftest fixture
        has_bookings,
    ):
        conn = db_protocol_rollback.connection

        store = SpaceCalendarBookings()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if has_bookings:
            # get space with bookings
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    booking b on s.space_id = b.space_id
                where   b.booking_status in ('PENDING', 'PAID', 'PASSED')
                order by random()
                limit   1;
                """
            )
        else:
            # get space without bookings
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                left join booking b on s.space_id = b.space_id
                where   b.booking_id is null
                order by random()
                limit   1;
                """
            )
        assert space_id

        extracted_calendar_request_fields_protocol = (
            ExtractedCalendarRequestFieldsProtocol(
                calendar_request_fields=CalendarRequestFields.model_validate(
                    {
                        'auth_code': DUMMY_AUTH_CODE,
                        'space_id': space_id,
                        'redirect_url': 'https://dev.asq.global',
                    }
                )
            )
        )
        store.input(extracted_calendar_request_fields_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, BookingsProtocol)

        assert bool(result.bookings) == has_bookings


@pytest.mark.asyncio
class TestSpaceCalendarAvailability:
    @staticmethod
    async def _get_calendars_protocol(calendars, has_deleted_calendars):
        for calendar in calendars:
            if has_deleted_calendars:
                calendar['calendar_deleted'] = True
        return CalendarsProtocol(calendars=calendars)

    @pytest.mark.parametrize(
        'has_availability',
        [True, False],
    )
    async def test_space_calendar_availability(
        self,
        db_protocol_rollback,  # conftest fixture
        has_availability,
    ):
        conn = db_protocol_rollback.connection

        store = SpaceCalendarAvailability()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if has_availability:
            # get space with availability records
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    space_availability sa on s.space_id = sa.space_id
                where   sa.slot_from > now() and sa.is_opened is false
                order by random()
                limit   1;
                """
            )
        else:
            # get space without availability records
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                left join space_availability sa on s.space_id = sa.space_id
                where   sa.space_id is null
                order by random()
                limit   1;
                """
            )
        assert space_id

        extracted_calendar_request_fields_protocol = (
            ExtractedCalendarRequestFieldsProtocol(
                calendar_request_fields=CalendarRequestFields.model_validate(
                    {
                        'auth_code': DUMMY_AUTH_CODE,
                        'space_id': space_id,
                        'redirect_url': 'https://dev.asq.global',
                    }
                )
            )
        )
        store.input(extracted_calendar_request_fields_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpacesAvailabilityProtocol)

        assert bool(result.spaces_availability) == has_availability


class SpecificCalendarTestCase(enum.Enum):
    HAS_SPECIFIC_CALENDAR = enum.auto()
    HAS_NO_CALENDAR_ID = enum.auto()
    HAS_NO_CALENDAR_WITH_SUCH_ID = enum.auto()


@pytest.mark.asyncio
class TestSpecificExternalCalendarById:
    @pytest.mark.parametrize(
        'test_case',
        [
            SpecificCalendarTestCase.HAS_SPECIFIC_CALENDAR,
            SpecificCalendarTestCase.HAS_NO_CALENDAR_ID,
            SpecificCalendarTestCase.HAS_NO_CALENDAR_WITH_SUCH_ID,
        ],
    )
    async def test_specific_external_calendar_by_id(
        self, test_case, mocked_calendar_client
    ):
        store = SpecificExternalCalendarById()

        calendar_id = (
            DUMMY_CALENDAR_ID
            if test_case
            != SpecificCalendarTestCase.HAS_NO_CALENDAR_WITH_SUCH_ID
            else 'fajkgaihfao'
        )

        extracted_calendar_request_fields_protocol = (
            ExtractedCalendarRequestFieldsProtocol(
                calendar_request_fields=CalendarRequestFields.model_validate(
                    {
                        'calendar_id': calendar_id
                        if test_case
                        != SpecificCalendarTestCase.HAS_NO_CALENDAR_ID
                        else None
                    }
                )
            )
        )
        store.input(extracted_calendar_request_fields_protocol)
        assert not store.is_active()

        calendar_client_protocol = CalendarClientProtocol(
            client=mocked_calendar_client
        )
        store.input(calendar_client_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CalendarProtocol)

        if test_case in (
            SpecificCalendarTestCase.HAS_NO_CALENDAR_ID,
            SpecificCalendarTestCase.HAS_NO_CALENDAR_WITH_SUCH_ID,
        ):
            assert not result.calendar
        else:
            assert result.calendar.calendar_id == DUMMY_CALENDAR_ID


class RestoredCalendarBookingEventsTestCase(enum.Enum):
    HAS_NO_PENDING_FOR_UPDATE_BOOKING_EVENTS = enum.auto()
    HAS_ONE_BOOKING_PENDING_FOR_UPDATE = enum.auto()
    ALL_EVENTS_DELETED = enum.auto()


@pytest.mark.asyncio
class TestRestoredCalendarBookingEvents:
    @staticmethod
    async def _get_booking(conn):
        booking = await conn.fetchrow(
            """
            select * from booking order by random() limit 1;
            """
        )
        assert booking
        return booking

    @staticmethod
    def _get_calendar_events_protocol(test_case, booking):
        event = {
            'calendar_id': DUMMY_CALENDAR_ID,
            'event_id': booking['booking_hash'],
            'event_uid': None,
            'summary': 'Summary',
            'description': None,
            'start': booking['booking_start'],
            'end': booking['booking_end'],
            'deleted': test_case
            == RestoredCalendarBookingEventsTestCase.ALL_EVENTS_DELETED,
            'created': datetime.now(),
            'updated': datetime.now() + timedelta(seconds=20),
            'attendees': None,
        }

        if (
            test_case
            == RestoredCalendarBookingEventsTestCase.HAS_NO_PENDING_FOR_UPDATE_BOOKING_EVENTS
        ):
            event[
                'event_id'
            ] = '15'  # ID with only digit is the ID for availability event

        if (
            test_case
            == RestoredCalendarBookingEventsTestCase.HAS_ONE_BOOKING_PENDING_FOR_UPDATE
        ):
            event['start'] = booking['booking_start'] + timedelta(days=1)
            event['end'] = booking['booking_end'] + timedelta(days=1)

        return CalendarEventsProtocol(
            calendar_events=[CalendarEventModel.model_validate(event)]
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            RestoredCalendarBookingEventsTestCase.HAS_NO_PENDING_FOR_UPDATE_BOOKING_EVENTS,
            RestoredCalendarBookingEventsTestCase.HAS_ONE_BOOKING_PENDING_FOR_UPDATE,
            RestoredCalendarBookingEventsTestCase.ALL_EVENTS_DELETED,
        ],
    )
    async def test_restored_calendar_booking_events(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_calendar_client,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        booking = await self._get_booking(conn)
        initial_slot_start = booking['booking_start']
        initial_slot_end = booking['booking_end']

        store = RestoredCalendarBookingEvents()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        calendar_clients_protocol = CalendarClientsProtocol(
            clients=[
                MultipleCalendarClientsModel.model_validate(
                    {
                        'client': mocked_calendar_client,
                        'calendar_id': DUMMY_CALENDAR_ID,
                    }
                )
                for _ in range(1, 2)
            ]
        )
        store.input(calendar_clients_protocol)
        assert not store.is_active()

        calendar_events_protocol = self._get_calendar_events_protocol(
            test_case, booking
        )
        store.input(calendar_events_protocol)
        assert store.is_active()

        booking_event_for_update = calendar_events_protocol.calendar_events[0]

        if (
            test_case
            == RestoredCalendarBookingEventsTestCase.HAS_ONE_BOOKING_PENDING_FOR_UPDATE
        ):
            assert booking_event_for_update.event_id == booking['booking_hash']
            assert booking_event_for_update.start != booking['booking_start']
            assert booking_event_for_update.end != booking['booking_end']

        result = await store.output()
        assert isinstance(result, CalendarEventsProtocol)

        if test_case in (
            RestoredCalendarBookingEventsTestCase.HAS_NO_PENDING_FOR_UPDATE_BOOKING_EVENTS,
        ):
            assert not result.calendar_events
        else:
            assert result.calendar_events
            restored_event = result.calendar_events[0]
            assert restored_event.start == initial_slot_start
            assert restored_event.end == initial_slot_end


class RestoredCalendarAvailabilityEventsTestCase(enum.Enum):
    HAS_ONLY_DELETED_EVENT = enum.auto()
    HAS_ONLY_CREATED_EVENT = enum.auto()
    HAS_ONLY_BOOKING_EVENT = enum.auto()
    HAS_NEITHER_AVAILABILITY_NOR_BOOKING_EVENT = enum.auto()
    HAS_CONFLICT_WITH_AVAILABILITY_LEFT_BOUNDARY = enum.auto()
    HAS_CONFLICT_WITH_AVAILABILITY_RIGHT_BOUNDARY = enum.auto()
    HAS_CONFLICT_WITH_AVAILABILITY_INSIDE_SLOT = enum.auto()
    HAS_CONFLICT_WITH_AVAILABILITY_WHOLE_SLOT = enum.auto()
    HAS_NO_CONFLICT_WITH_AVAILABILITY = enum.auto()
    HAS_NO_CONFLICT_WITH_AVAILABILITY_CLOSE_TO_LEFT_BOUNDARY = enum.auto()
    HAS_NO_CONFLICT_WITH_AVAILABILITY_CLOSE_TO_RIGHT_BOUNDARY = enum.auto()
    HAS_CONFLICT_WITH_BOOKING_LEFT_BOUNDARY = enum.auto()
    HAS_CONFLICT_WITH_BOOKING_RIGHT_BOUNDARY = enum.auto()
    HAS_NO_CONFLICT_WITH_BOOKING = enum.auto()
    HAS_INACTIVE_BOOKING = enum.auto()


FIRST_EXTERNAL_EVENT_UID = 'evt_external_606eea89365589003cb3dd2b'
SECOND_EXTERNAL_EVENT_UID = 'evt_external_606eeaf885919000484bb858'


@pytest.mark.asyncio
class TestRestoredCalendarAvailabilityEvents:
    @staticmethod
    async def _get_availability_event(conn, test_case):
        availability_event = await conn.fetchrow(
            """
            select sa.* from space_availability sa order by random() limit 1;
            """
        )
        assert availability_event
        return availability_event

    @staticmethod  # noqa: C901
    async def _get_calendar_events_protocol(  # noqa: C901
        test_case, availability_event, conflicting_availability_event, booking
    ):
        created = datetime.now()

        event = {
            'calendar_id': availability_event['calendar_id'],
            'event_id': None,
            'event_uid': availability_event['calendar_event_uid']
            if test_case
            != RestoredCalendarAvailabilityEventsTestCase.HAS_NEITHER_AVAILABILITY_NOR_BOOKING_EVENT
            else None,
            'summary': None,
            'description': None,
            'start': availability_event['slot_from'],
            'end': availability_event['slot_to'],
            'deleted': test_case
            == RestoredCalendarAvailabilityEventsTestCase.HAS_ONLY_DELETED_EVENT,
            'created': created,
            'updated': datetime.now()
            if test_case
            != RestoredCalendarAvailabilityEventsTestCase.HAS_ONLY_CREATED_EVENT
            else created,
            'attendees': None,
        }

        if (
            test_case
            == RestoredCalendarAvailabilityEventsTestCase.HAS_ONLY_BOOKING_EVENT
        ):
            event['event_id'] = 'cb1bc28'
            event['event_uid'] = None
        elif (
            test_case
            == RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_AVAILABILITY_LEFT_BOUNDARY
        ):
            # calendar event moved to 14:30 - 15:30 so it overlaps the existing availability record
            event['start'] = conflicting_availability_event[
                'slot_from'
            ] - timedelta(minutes=30)
            event['end'] = conflicting_availability_event[
                'slot_from'
            ] + timedelta(minutes=30)
        elif (
            test_case
            == RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_AVAILABILITY_RIGHT_BOUNDARY
        ):
            # calendar event moved to 16:00 - 18:00 so it overlaps the existing availability record
            event['start'] = conflicting_availability_event[
                'slot_to'
            ] - timedelta(hours=1)
            event['end'] = conflicting_availability_event[
                'slot_to'
            ] + timedelta(hours=1)
        elif (
            test_case
            == RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_AVAILABILITY_INSIDE_SLOT
        ):
            # calendar event moved to 16:00 - 16:30 so it overlaps the existing availability record
            event['start'] = conflicting_availability_event[
                'slot_to'
            ] - timedelta(hours=1)
            event['end'] = conflicting_availability_event[
                'slot_to'
            ] + timedelta(minutes=30)
        elif (
            test_case
            == RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_AVAILABILITY_WHOLE_SLOT
        ):
            # calendar event moved to 14:00 - 20:00 so it overlaps the existing availability record
            event['start'] = conflicting_availability_event[
                'slot_from'
            ] - timedelta(hours=1)
            event['end'] = conflicting_availability_event[
                'slot_to'
            ] + timedelta(hours=3)
        elif (
            test_case
            == RestoredCalendarAvailabilityEventsTestCase.HAS_NO_CONFLICT_WITH_AVAILABILITY
        ):
            # calendar event moved to 21:00 - 22:00 so doesn't overlap the existing availability record
            event['start'] = conflicting_availability_event[
                'slot_to'
            ] + timedelta(hours=4)
            event['end'] = conflicting_availability_event[
                'slot_to'
            ] + timedelta(hours=5)
        elif (
            test_case
            == RestoredCalendarAvailabilityEventsTestCase.HAS_NO_CONFLICT_WITH_AVAILABILITY_CLOSE_TO_LEFT_BOUNDARY
        ):
            # calendar event moved to 14:00 - 15:00 so doesn't overlap the existing availability record
            event['start'] = conflicting_availability_event[
                'slot_from'
            ] - timedelta(hours=1)
            event['end'] = conflicting_availability_event['slot_from']
        elif (
            test_case
            == RestoredCalendarAvailabilityEventsTestCase.HAS_NO_CONFLICT_WITH_AVAILABILITY_CLOSE_TO_RIGHT_BOUNDARY
        ):
            # calendar event moved to 17:00 - 18:00 so it doesn't overlap the existing availability record
            event['start'] = conflicting_availability_event['slot_to']
            event['end'] = conflicting_availability_event[
                'slot_to'
            ] + timedelta(hours=1)
        elif (
            test_case
            == RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_BOOKING_LEFT_BOUNDARY
        ):
            # calendar event moved to 08:00 - 09:30 so it overlaps the existing booking record
            event['start'] = booking['slot_start'] - timedelta(hours=1)
            event['end'] = booking['slot_start'] + timedelta(minutes=30)
        elif (
            test_case
            == RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_BOOKING_RIGHT_BOUNDARY
        ):
            # calendar event moved to 10:30 - 13:00 so it overlaps the existing booking record
            event['start'] = booking['slot_end'] - timedelta(minutes=30)
            event['end'] = booking['slot_end'] + timedelta(hours=2)
        elif (
            test_case
            == RestoredCalendarAvailabilityEventsTestCase.HAS_NO_CONFLICT_WITH_BOOKING
        ):
            # calendar event moved to 12:00 - 13:00 so it overlaps the existing booking record
            event['start'] = booking['slot_end'] + timedelta(hours=1)
            event['end'] = booking['slot_end'] + timedelta(hours=2)
        elif (
            test_case
            == RestoredCalendarAvailabilityEventsTestCase.HAS_INACTIVE_BOOKING
        ):
            # calendar event moved to 09:00 - 11:00, this is possible as the booking is inactive
            event['start'] = booking['slot_start']
            event['end'] = booking['slot_end']

        return CalendarEventsProtocol(
            calendar_events=[CalendarEventModel.model_validate(event)]
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            RestoredCalendarAvailabilityEventsTestCase.HAS_ONLY_DELETED_EVENT,
            RestoredCalendarAvailabilityEventsTestCase.HAS_ONLY_CREATED_EVENT,
            RestoredCalendarAvailabilityEventsTestCase.HAS_ONLY_BOOKING_EVENT,
            RestoredCalendarAvailabilityEventsTestCase.HAS_NEITHER_AVAILABILITY_NOR_BOOKING_EVENT,
            RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_AVAILABILITY_LEFT_BOUNDARY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_AVAILABILITY_RIGHT_BOUNDARY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_AVAILABILITY_INSIDE_SLOT,
            RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_AVAILABILITY_WHOLE_SLOT,
            RestoredCalendarAvailabilityEventsTestCase.HAS_NO_CONFLICT_WITH_AVAILABILITY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_NO_CONFLICT_WITH_AVAILABILITY_CLOSE_TO_LEFT_BOUNDARY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_NO_CONFLICT_WITH_AVAILABILITY_CLOSE_TO_RIGHT_BOUNDARY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_BOOKING_LEFT_BOUNDARY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_BOOKING_RIGHT_BOUNDARY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_NO_CONFLICT_WITH_BOOKING,
            RestoredCalendarAvailabilityEventsTestCase.HAS_INACTIVE_BOOKING,
        ],
    )
    async def test_restored_calendar_availability_events(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_calendar_client,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        # truncate tables
        await truncate_table(conn, 'space_availability', is_cascade=True)
        await truncate_table(conn, 'booking', is_cascade=True)

        # get any space ID
        space_id = await conn.fetchval(
            """select space_id from "space" order by random() limit 1;"""
        )
        assert space_id

        # create calendar records
        access = await conn.fetchrow(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            values(
                (select account_id from account order by random() limit 1),
                $1, $2, $3, $4, now(), $5, 'google'
            )
            returning *;
            """,
            space_id,
            DUMMY_CALENDAR_PROFILE_ID,
            DUMMY_CALENDAR_ACCESS_TOKEN,
            DUMMY_CALENDAR_REFRESH_TOKEN,
            DUMMY_CALENDAR_PROVIDER_NAME,
        )
        assert access

        calendar = await conn.fetchrow(
            """
            insert into space_calendar(space_id, calendar_id, space_calendar_access_id, calendar_name)
            select $1, $2, $3, 'Test calendar'
            returning *;
            """,
            access['space_id'],
            DUMMY_CALENDAR_ID + str(access['space_calendar_access_id']),
            access['space_calendar_access_id'],
        )
        assert calendar

        # first availability record start is 10:00, end is 12:00
        first_availability_start = datetime.now().replace(
            hour=10, minute=0, second=0
        )
        first_availability_end = datetime.now().replace(
            hour=12, minute=0, second=0
        )

        # insert first availability record which will be acting as external event
        availability_event = await conn.fetchrow(
            """
            insert into space_availability(space_id, slot_from, slot_to, is_opened, calendar_event_uid, calendar_id)
            select $1, $2, $3, false, $4, $5
            returning *;
            """,
            space_id,
            first_availability_start,
            first_availability_end,
            FIRST_EXTERNAL_EVENT_UID,
            calendar['calendar_id'],
        )
        assert availability_event
        initial_slot_from = availability_event['slot_from']
        initial_slot_to = availability_event['slot_to']

        # second availability record start is 15:00, end is 17:00
        second_availability_start = datetime.now().replace(
            hour=15, minute=0, second=0
        )
        second_availability_end = datetime.now().replace(
            hour=17, minute=0, second=0
        )

        # insert second availability record which will be in conflict with the calendar event
        conflicting_availability_event = await conn.fetchrow(
            """
            insert into space_availability(space_id, slot_from, slot_to, is_opened, calendar_event_uid, calendar_id)
            select $1, $2, $3, false, $4, $5
            returning *;
            """,
            space_id,
            second_availability_start,
            second_availability_end,
            SECOND_EXTERNAL_EVENT_UID,
            calendar['calendar_id'],
        )
        assert conflicting_availability_event

        # insert booking from 09:00 to 11:00
        booking_status = (
            BookingStatusTypes.CANCELLED.value
            if test_case
            == RestoredCalendarAvailabilityEventsTestCase.HAS_INACTIVE_BOOKING
            else BookingStatusTypes.PAID.value
        )
        booking = await conn.fetchrow(
            """
            insert into booking(
                space_id, organisation_id, slot_start, slot_end, booking_status, booking_type, booking_hash
            )
            values(
                $1,
                (
                    select  o.organisation_id
                    from    organisation o
                    join    venue v on o.organisation_id = v.organisation_id
                    join    "space" s on v.venue_id = s.venue_id
                    where   s.space_id = $1
                    limit   1
                ),
                $2, $3, $4::bookingstatuses, 'DIRECT'::bookingtypes, 'sdfhkhhf'
            )
            returning *;
            """,
            space_id,
            datetime.now().replace(hour=9, minute=0),
            datetime.now().replace(hour=11, minute=0),
            booking_status,
        )
        assert booking

        store = RestoredCalendarAvailabilityEvents()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        calendar_clients_protocol = CalendarClientsProtocol(
            clients=[
                MultipleCalendarClientsModel.model_validate(
                    {
                        'client': mocked_calendar_client,
                        'calendar_id': calendar['calendar_id'],
                    }
                )
                for _ in range(1, 2)
            ]
        )
        store.input(calendar_clients_protocol)
        assert not store.is_active()

        calendar_events_protocol = await self._get_calendar_events_protocol(
            test_case,
            availability_event,
            conflicting_availability_event,
            booking,
        )
        store.input(calendar_events_protocol)
        assert not store.is_active()

        availability_event_for_update = (
            calendar_events_protocol.calendar_events[0]
        )

        if test_case in (
            RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_AVAILABILITY_LEFT_BOUNDARY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_AVAILABILITY_RIGHT_BOUNDARY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_AVAILABILITY_INSIDE_SLOT,
            RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_AVAILABILITY_WHOLE_SLOT,
            RestoredCalendarAvailabilityEventsTestCase.HAS_NO_CONFLICT_WITH_AVAILABILITY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_BOOKING_LEFT_BOUNDARY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_CONFLICT_WITH_BOOKING_RIGHT_BOUNDARY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_NO_CONFLICT_WITH_BOOKING,
        ):
            assert (
                availability_event_for_update.start
                != availability_event['slot_from']
            )
            assert (
                availability_event_for_update.end
                != availability_event['slot_to']
            )

        extracted_account_protocol = AccountProtocol(
            account=account_protocol.account
        )
        store.input(extracted_account_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpacesAvailabilityProtocol)

        new_availability_slots = await conn.fetchrow(
            """
            select * from space_availability where space_availability_id = $1;
            """,
            availability_event['space_availability_id'],
        )
        assert new_availability_slots

        if test_case in (
            RestoredCalendarAvailabilityEventsTestCase.HAS_ONLY_DELETED_EVENT,
            RestoredCalendarAvailabilityEventsTestCase.HAS_ONLY_CREATED_EVENT,
            RestoredCalendarAvailabilityEventsTestCase.HAS_ONLY_BOOKING_EVENT,
            RestoredCalendarAvailabilityEventsTestCase.HAS_NEITHER_AVAILABILITY_NOR_BOOKING_EVENT,
            RestoredCalendarAvailabilityEventsTestCase.HAS_NO_CONFLICT_WITH_AVAILABILITY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_NO_CONFLICT_WITH_AVAILABILITY_CLOSE_TO_LEFT_BOUNDARY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_NO_CONFLICT_WITH_AVAILABILITY_CLOSE_TO_RIGHT_BOUNDARY,
            RestoredCalendarAvailabilityEventsTestCase.HAS_NO_CONFLICT_WITH_BOOKING,
            RestoredCalendarAvailabilityEventsTestCase.HAS_INACTIVE_BOOKING,
        ):
            assert not result.spaces_availability
        else:
            assert result.spaces_availability
            conflicting_event = result.spaces_availability[0]
            assert (
                conflicting_event.slot_from
                == int(initial_slot_from.timestamp())
                == int(new_availability_slots['slot_from'].timestamp())
            )
            assert (
                conflicting_event.slot_to
                == int(initial_slot_to.timestamp())
                == int(new_availability_slots['slot_to'].timestamp())
            )


class CalendarClientTestCase(enum.Enum):
    GET_NEW_TOKENS_FROM_AUTH_CODE = enum.auto()
    SECOND_REQUEST_WITH_SAME_AUTH_CODE = enum.auto()
    NO_AUTH_CODE_PROVIDED_GET_TOKENS_FROM_DATABASE = enum.auto()
    NO_AUTH_CODE_PROVIDED_AND_NO_TOKENS_IN_DATABASE = enum.auto()
    NO_AUTH_CODE_PROVIDED_GET_EXPIRED_TOKENS_FROM_DATABASE = enum.auto()
    NO_DATABASE_TOKENS_AND_AUTH_CODE = enum.auto()
    AUTH_CODE_REQUEST_FAILED_GET_DATABASE_TOKENS = enum.auto()
    HAS_NO_ACCESS_DETAILS = enum.auto()
    HAS_NO_CALENDARS = enum.auto()
    THREE_CLIENTS_READY = enum.auto()
    THREE_CLIENTS_READY_TOKENS_EXPIRED = enum.auto()
    TWO_CLIENTS_READY_OUT_OF_THREE_NO_ACCESS_TOKENS = enum.auto()
    TWO_CLIENT_READY_OUT_OF_THREE_NO_MATCHING_ACCESS_ID = enum.auto()


@pytest.mark.asyncio
class TestCalendarClient:
    @staticmethod
    async def _get_single_space_calendar_access_protocol(test_case):
        if test_case in (
            CalendarClientTestCase.GET_NEW_TOKENS_FROM_AUTH_CODE,
            CalendarClientTestCase.NO_AUTH_CODE_PROVIDED_AND_NO_TOKENS_IN_DATABASE,
            CalendarClientTestCase.NO_DATABASE_TOKENS_AND_AUTH_CODE,
        ):
            access = {}
        else:
            access = {
                'space_calendar_access_id': 1,
                'access_token': cipher_token(DUMMY_CALENDAR_ACCESS_TOKEN),
                'refresh_token': cipher_token(DUMMY_CALENDAR_REFRESH_TOKEN),
                'token_expiration': datetime.now(),
                'profile_id': DUMMY_CALENDAR_PROFILE_ID,
                'provider_name': DUMMY_CALENDAR_PROVIDER_NAME,
                'provider_service': 'google',
            }
        return SingleSpaceCalendarAccessProtocol(
            access_details=SpaceCalendarAccessModel.model_validate(access)
        )

    @staticmethod
    async def _get_extracted_calendar_request_fields_protocol(
        test_case, space_id
    ):
        fields = {}

        if test_case in (
            CalendarClientTestCase.GET_NEW_TOKENS_FROM_AUTH_CODE,
            CalendarClientTestCase.SECOND_REQUEST_WITH_SAME_AUTH_CODE,
            CalendarClientTestCase.AUTH_CODE_REQUEST_FAILED_GET_DATABASE_TOKENS,
        ):
            fields['auth_code'] = '12345678901234567890123456789012'
            fields['provider_name'] = DUMMY_CALENDAR_PROVIDER_NAME
            fields['space_id'] = space_id
        elif test_case in (
            CalendarClientTestCase.NO_AUTH_CODE_PROVIDED_GET_TOKENS_FROM_DATABASE,
            CalendarClientTestCase.NO_AUTH_CODE_PROVIDED_AND_NO_TOKENS_IN_DATABASE,
            CalendarClientTestCase.NO_AUTH_CODE_PROVIDED_GET_EXPIRED_TOKENS_FROM_DATABASE,
            CalendarClientTestCase.NO_DATABASE_TOKENS_AND_AUTH_CODE,
        ):
            fields['space_id'] = space_id
        return ExtractedCalendarRequestFieldsProtocol(
            calendar_request_fields=CalendarRequestFields.model_validate(
                fields
            )
        )

    @staticmethod
    async def _before_test_preparations(test_case, monkeypatch):
        def _is_authorization_expired(*args, **kwargs):
            is_expired = False

            if (
                test_case
                == CalendarClientTestCase.NO_AUTH_CODE_PROVIDED_GET_EXPIRED_TOKENS_FROM_DATABASE
            ):
                is_expired = True
            return is_expired

        def _refresh_authorization(*args, **kwargs):
            cli = args[0]
            cli.auth.access_token = DUMMY_CALENDAR_ACCESS_TOKEN[:-1]
            cli.auth.refresh_token = DUMMY_CALENDAR_REFRESH_TOKEN[:-1]
            cli.auth.token_expiration = (
                f'{datetime.now(tz=pytz.utc):%Y-%m-%d %H:%M:%S}'
            )
            return {
                'access_token': cli.auth.access_token,
                'refresh_token': cli.auth.refresh_token,
                'token_expiration': cli.auth.token_expiration,
            }

        def _get_authorization_from_code(*args, **kwargs):
            if test_case in (
                CalendarClientTestCase.AUTH_CODE_REQUEST_FAILED_GET_DATABASE_TOKENS,
            ):
                raise ZeroDivisionError

            cli = args[0]
            cli.auth.access_token = DUMMY_CALENDAR_ACCESS_TOKEN
            cli.auth.refresh_token = DUMMY_CALENDAR_REFRESH_TOKEN
            cli.auth.token_expiration = (
                f'{datetime.now(tz=pytz.utc):%Y-%m-%d %H:%M:%S}'
            )
            return {
                'access_token': cli.auth.access_token,
                'refresh_token': cli.auth.refresh_token,
                'token_expiration': cli.auth.token_expiration,
            }

        def _list_profiles(*args, **kwargs):
            profile = {
                'provider_name': DUMMY_CALENDAR_PROVIDER_NAME,
                'profile_connected': True,
                'profile_id': DUMMY_CALENDAR_PROFILE_ID,
                'provider_service': 'google',
            }

            return [profile]

        monkeypatch.setattr(
            Client,
            'get_authorization_from_code',
            _get_authorization_from_code,
            raising=False,
        )
        monkeypatch.setattr(
            Client,
            'is_authorization_expired',
            _is_authorization_expired,
            raising=False,
        )
        monkeypatch.setattr(
            Client,
            'refresh_authorization',
            _refresh_authorization,
            raising=False,
        )
        monkeypatch.setattr(
            Client,
            'list_profiles',
            _list_profiles,
            raising=False,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            CalendarClientTestCase.GET_NEW_TOKENS_FROM_AUTH_CODE,
            CalendarClientTestCase.SECOND_REQUEST_WITH_SAME_AUTH_CODE,
            CalendarClientTestCase.NO_AUTH_CODE_PROVIDED_GET_TOKENS_FROM_DATABASE,
            CalendarClientTestCase.NO_AUTH_CODE_PROVIDED_AND_NO_TOKENS_IN_DATABASE,
            CalendarClientTestCase.NO_AUTH_CODE_PROVIDED_GET_EXPIRED_TOKENS_FROM_DATABASE,
            CalendarClientTestCase.NO_DATABASE_TOKENS_AND_AUTH_CODE,
        ],
    )
    async def test_calendar_client(
        self,
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        monkeypatch,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = account_protocol.account

        account_id = account_protocol.account.account_id

        # get space ID
        space_id = await conn.fetchval(
            'select space_id from "space" order by random() limit 1;'
        )
        assert space_id

        store = CalendarClient(request=req)

        await self._before_test_preparations(test_case, monkeypatch)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_calendar_request_fields_protocol = (
            await self._get_extracted_calendar_request_fields_protocol(
                test_case, space_id
            )
        )
        store.input(extracted_calendar_request_fields_protocol)
        assert not store.is_active()

        single_space_calendar_access_protocol = (
            await self._get_single_space_calendar_access_protocol(test_case)
        )
        store.input(single_space_calendar_access_protocol)
        assert store.is_active()

        if test_case in (
            CalendarClientTestCase.SECOND_REQUEST_WITH_SAME_AUTH_CODE,
        ):
            intro_protocol = IntroProtocol(
                request=make_mocked_request('POST', '/')
            )
            store.input(intro_protocol)
            assert store.is_active()  # still active

        result = await store.output()
        assert isinstance(result, CalendarClientProtocol)
        assert result.client

        if test_case in (
            CalendarClientTestCase.GET_NEW_TOKENS_FROM_AUTH_CODE,
            CalendarClientTestCase.SECOND_REQUEST_WITH_SAME_AUTH_CODE,
        ):
            # check the tokens obtained from the code are saved to the database and client object
            space_calendar_access = await conn.fetchrow(
                """
                select * from space_calendar_access where account_id = $1;
                """,
                account_id,
            )
            assert space_calendar_access
            assert (
                decipher_token(space_calendar_access['access_token'])
                == result.client.auth.access_token
                == DUMMY_CALENDAR_ACCESS_TOKEN
            )
            assert (
                decipher_token(space_calendar_access['refresh_token'])
                == result.client.auth.refresh_token
                == DUMMY_CALENDAR_REFRESH_TOKEN
            )
            assert space_calendar_access['token_expiration']

        if (
            test_case
            == CalendarClientTestCase.NO_AUTH_CODE_PROVIDED_AND_NO_TOKENS_IN_DATABASE
        ):
            # check the client is using backup tokens from database (no tokens in the database)
            assert not result.client.auth.access_token
            assert not result.client.auth.refresh_token
            assert not result.client.auth.token_expiration

        if test_case in (
            CalendarClientTestCase.NO_AUTH_CODE_PROVIDED_GET_TOKENS_FROM_DATABASE,
            CalendarClientTestCase.AUTH_CODE_REQUEST_FAILED_GET_DATABASE_TOKENS,
        ):
            # check the client is using backup tokens from database
            assert (
                result.client.auth.access_token == DUMMY_CALENDAR_ACCESS_TOKEN
            )
            assert (
                result.client.auth.refresh_token
                == DUMMY_CALENDAR_REFRESH_TOKEN
            )
            assert result.client.auth.token_expiration

        if (
            test_case
            == CalendarClientTestCase.NO_AUTH_CODE_PROVIDED_GET_EXPIRED_TOKENS_FROM_DATABASE
        ):
            # check the expired database tokens were replaced with fresh ones
            space_calendar_access = await conn.fetchrow(
                """
                select * from space_calendar_access where account_id = $1;
                """,
                account_id,
            )
            assert space_calendar_access
            assert (
                space_calendar_access['access_token']
                == cipher_token(result.client.auth.access_token)
                == cipher_token(DUMMY_CALENDAR_ACCESS_TOKEN[:-1])
            )
            assert (
                space_calendar_access['refresh_token']
                == cipher_token(result.client.auth.refresh_token)
                == cipher_token(DUMMY_CALENDAR_REFRESH_TOKEN[:-1])
            )
            assert space_calendar_access['token_expiration']

        if (
            test_case
            == CalendarClientTestCase.NO_DATABASE_TOKENS_AND_AUTH_CODE
        ):
            # check the client is using no tokens
            assert not result.client.auth.access_token
            assert not result.client.auth.refresh_token
            assert not result.client.auth.token_expiration


@pytest.mark.asyncio
class TestCalendarClients:
    @staticmethod
    async def _get_multiple_space_calendar_access_protocol(test_case, conn):
        if test_case == CalendarClientTestCase.HAS_NO_ACCESS_DETAILS:
            return MultipleSpaceCalendarAccessProtocol(access_details=[])

        # create 2 access records
        space_calendar_access = await conn.fetch(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            values(
                (select account_id from account order by random() limit 1),
                (select space_id from "space" order by random() limit 1),
                $1, $2, $3, now(), $4, 'google'
            ),
            (
                (select account_id from account order by random() limit 1),
                (select space_id from "space" order by random() limit 1),
                $1, $2, $3, now(), $4, 'google'
            ),
            (
                (select account_id from account order by random() limit 1),
                (select space_id from "space" order by random() limit 1),
                $1, $2, $3, now(), $4, 'google'
            )
            returning *;
            """,
            DUMMY_CALENDAR_PROFILE_ID,
            cipher_token(DUMMY_CALENDAR_ACCESS_TOKEN),
            cipher_token(DUMMY_CALENDAR_REFRESH_TOKEN),
            DUMMY_CALENDAR_PROVIDER_NAME,
        )
        assert space_calendar_access

        return MultipleSpaceCalendarAccessProtocol(
            access_details=[
                SpaceCalendarAccessModel(**access)
                for access in space_calendar_access
            ]
        )

    @staticmethod
    async def _get_calendars_protocol(test_case, conn, space_calendar_access):
        calendars = []
        if test_case == CalendarClientTestCase.HAS_NO_CALENDARS:
            return CalendarsProtocol(calendars=calendars)

        if (
            test_case
            == CalendarClientTestCase.TWO_CLIENTS_READY_OUT_OF_THREE_NO_ACCESS_TOKENS
        ):
            del space_calendar_access[-1]
        elif (
            test_case
            == CalendarClientTestCase.TWO_CLIENT_READY_OUT_OF_THREE_NO_MATCHING_ACCESS_ID
        ):
            last_access = space_calendar_access[-1]
            last_access_id = last_access.space_calendar_access_id
            del space_calendar_access[-1]
            space_calendar_access[1].space_calendar_access_id = last_access_id

        for access in space_calendar_access:
            calendar = await conn.fetchrow(
                """
                insert into space_calendar(space_id, calendar_id, space_calendar_access_id, calendar_name)
                select  $1, $2, $3, 'Test calendar'
                returning *;
                """,
                access.space_id,
                DUMMY_CALENDAR_ID + str(access.space_id),
                access.space_calendar_access_id,
            )
            assert calendar
            calendar = dict(calendar)
            calendar['calendar_deleted'] = calendar['is_deleted']
            calendar['profile_id'] = access.profile_id
            calendars.append(CalendarModel.model_validate(calendar))

        return CalendarsProtocol(calendars=calendars)

    @staticmethod
    async def _before_test_preparations(conn, test_case, monkeypatch):
        def _is_authorization_expired(*args, **kwargs):
            is_expired = False

            if (
                test_case
                == CalendarClientTestCase.THREE_CLIENTS_READY_TOKENS_EXPIRED
            ):
                is_expired = True
            return is_expired

        def _refresh_authorization(*args, **kwargs):
            cli = args[0]
            cli.auth.access_token = DUMMY_CALENDAR_ACCESS_TOKEN[:-1]
            cli.auth.refresh_token = DUMMY_CALENDAR_REFRESH_TOKEN[:-1]
            cli.auth.token_expiration = (
                f'{datetime.now(tz=pytz.utc):%Y-%m-%d %H:%M:%S}'
            )
            return {
                'access_token': cli.auth.access_token,
                'refresh_token': cli.auth.refresh_token,
                'token_expiration': cli.auth.token_expiration,
            }

        monkeypatch.setattr(
            Client,
            'is_authorization_expired',
            _is_authorization_expired,
            raising=False,
        )
        monkeypatch.setattr(
            Client,
            'refresh_authorization',
            _refresh_authorization,
            raising=False,
        )

        await conn.execute(
            """
            delete from space_calendar_access;
            """
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            CalendarClientTestCase.HAS_NO_ACCESS_DETAILS,
            CalendarClientTestCase.HAS_NO_CALENDARS,
            CalendarClientTestCase.THREE_CLIENTS_READY,
            CalendarClientTestCase.THREE_CLIENTS_READY_TOKENS_EXPIRED,
            CalendarClientTestCase.TWO_CLIENTS_READY_OUT_OF_THREE_NO_ACCESS_TOKENS,
            CalendarClientTestCase.TWO_CLIENT_READY_OUT_OF_THREE_NO_MATCHING_ACCESS_ID,
        ],
    )
    async def test_calendar_clients(
        self,
        db_protocol_rollback,  # conftest fixture
        monkeypatch,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = CalendarClients()

        await self._before_test_preparations(conn, test_case, monkeypatch)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        multiple_space_calendar_access_protocol = (
            await self._get_multiple_space_calendar_access_protocol(
                test_case, conn
            )
        )
        store.input(multiple_space_calendar_access_protocol)
        assert not store.is_active()
        space_calendar_access = (
            multiple_space_calendar_access_protocol.access_details
        )
        if (
            test_case
            == CalendarClientTestCase.TWO_CLIENT_READY_OUT_OF_THREE_NO_MATCHING_ACCESS_ID
        ):
            space_calendar_access[1].space_calendar_access_id += 1

        calendars_protocol = await self._get_calendars_protocol(
            test_case, conn, space_calendar_access
        )
        store.input(calendars_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CalendarClientsProtocol)

        if test_case in (
            CalendarClientTestCase.HAS_NO_ACCESS_DETAILS,
            CalendarClientTestCase.HAS_NO_CALENDARS,
        ):
            assert not result.clients
        elif test_case == CalendarClientTestCase.THREE_CLIENTS_READY:
            assert len(result.clients) == len(space_calendar_access)
            for client in result.clients:
                assert (
                    client.client.auth.access_token
                    == DUMMY_CALENDAR_ACCESS_TOKEN
                )
                assert (
                    client.client.auth.refresh_token
                    == DUMMY_CALENDAR_REFRESH_TOKEN
                )
                assert client.client.auth.token_expiration
                assert client.calendar_id in [
                    calendar.calendar_id
                    for calendar in calendars_protocol.calendars
                ]
        elif (
            test_case
            == CalendarClientTestCase.THREE_CLIENTS_READY_TOKENS_EXPIRED
        ):
            assert len(result.clients) == len(space_calendar_access)
            for client in result.clients:
                assert (
                    client.client.auth.access_token
                    == DUMMY_CALENDAR_ACCESS_TOKEN[:-1]
                )
                assert (
                    client.client.auth.refresh_token
                    == DUMMY_CALENDAR_REFRESH_TOKEN[:-1]
                )
                assert client.client.auth.token_expiration
                assert client.calendar_id in [
                    calendar.calendar_id
                    for calendar in calendars_protocol.calendars
                ]

                # check tokens in the database were successfully updated
                access = await conn.fetch(
                    """
                    select  access_token = $3 as is_updated
                    from    space_calendar_access
                    where   space_calendar_access_id in ($1, $2);
                    """,
                    multiple_space_calendar_access_protocol.access_details[
                        0
                    ].space_calendar_access_id,
                    multiple_space_calendar_access_protocol.access_details[
                        1
                    ].space_calendar_access_id,
                    cipher_token(DUMMY_CALENDAR_ACCESS_TOKEN[:-1]),
                )
                access = [record['is_updated'] for record in access]
                assert all(access)
        elif test_case in (
            CalendarClientTestCase.TWO_CLIENTS_READY_OUT_OF_THREE_NO_ACCESS_TOKENS,
            CalendarClientTestCase.TWO_CLIENT_READY_OUT_OF_THREE_NO_MATCHING_ACCESS_ID,
        ):
            assert len(result.clients) == 2


@pytest.mark.asyncio
class TestUnlinkedCalendar:
    @staticmethod
    async def _get_space_protocol(conn, space_id):
        space = await conn.fetchrow(
            """
            select  s.*
            from    "space" s
            where   s.space_id = $1;
            """,
            space_id,
        )
        assert space
        return SpaceProtocol(space=SpaceModel(**space))

    @staticmethod
    async def _add_calendar(test_case, conn, space_id, account_id):
        if test_case in (
            'unlink_synchronized_space_calendar',
            'space_has_no_synchronized_calendar',
            'space_gets_deactivated_with_synchronized_calendar',
        ):
            # add calendars
            access = await conn.fetchrow(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                    provider_service
                )
                select  $1, $2, $3, $4, $5, now(), $6, 'google'
                returning *;
                """,
                account_id,
                space_id,
                DUMMY_CALENDAR_PROFILE_ID,
                DUMMY_CALENDAR_ACCESS_TOKEN,
                DUMMY_CALENDAR_REFRESH_TOKEN,
                DUMMY_CALENDAR_PROVIDER_NAME,
            )
            assert access

            await conn.execute(
                """
                insert into space_calendar(
                    space_id, calendar_id, space_calendar_access_id, calendar_name, is_synchronized
                )
                select $1, $2, $3, 'Test calendar', $4;
                """,
                access['space_id'],
                DUMMY_CALENDAR_ID,
                access['space_calendar_access_id'],
                test_case
                in (
                    'unlink_synchronized_space_calendar',
                    'space_gets_deactivated_with_synchronized_calendar',
                ),
            )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                'unlink_synchronized_space_calendar',
                not_raises(Exception),
            ),
            (
                'space_has_no_synchronized_calendar',
                not_raises(Exception),
            ),
            (
                'space_has_no_calendars_calendars',
                not_raises(Exception),
            ),
            (
                'space_gets_deactivated_with_synchronized_calendar',
                not_raises(Exception),
            ),
            (
                'skip_calendar_deactivation_if_space_status_becomes_active',
                not_raises(Exception),
            ),
            (
                'no_space_id_provided',
                pytest.raises(RecordUpdatingError),
            ),
        ],
    )
    async def test_unlinked_calendar(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_calendar_client,  # conftest fixture
        get_vendor,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = get_vendor

        store = UnlinkedCalendar(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        account_id = get_vendor.account_id
        if test_case == 'no_space_id_provided':
            space_id = None
        else:
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                where   a.account_id = $1
                order   by random()
                limit   1;
                """,
                account_id,
            )
            assert space_id

        if test_case in (
            'space_gets_deactivated_with_synchronized_calendar',
            'skip_calendar_deactivation_if_space_status_becomes_active',
        ):
            space_protocol = await self._get_space_protocol(conn, space_id)
            if (
                test_case
                == 'space_gets_deactivated_with_synchronized_calendar'
            ):
                space_protocol.space.is_active = False
            store.input(space_protocol)
        else:
            extracted_calendar_request_fields_protocol = (
                ExtractedCalendarRequestFieldsProtocol(
                    calendar_request_fields=CalendarRequestFields(
                        **{
                            'space_id': space_id,
                        }
                    )
                )
            )
            store.input(extracted_calendar_request_fields_protocol)
        assert store.is_active()

        await self._add_calendar(test_case, conn, space_id, account_id)

        with expected_error:
            result = await store.output()
            assert isinstance(result, CalendarProtocol)
            assert bool(result.calendar) == (
                test_case
                in (
                    'unlink_synchronized_space_calendar',
                    'space_gets_deactivated_with_synchronized_calendar',
                )
            )

            # check user has no synchronized calendars
            user_calendars = await conn.fetch(
                """
                select  sc.*
                from    space_calendar sc
                join    space_calendar_access sca on sc.space_calendar_access_id = sca.space_calendar_access_id
                where   sca.account_id = $1 and sca.space_id = $2;
                """,
                account_id,
                space_id,
            )

            if user_calendars:
                assert not all(
                    calendar['is_synchronized'] for calendar in user_calendars
                )


class AvailabilityCalendarReferenceTestCase(enum.Enum):
    # tests for CreatedAvailabilityCalendarReference
    HAS_AVAILABILITY_INPUT = enum.auto()
    HAS_NO_AVAILABILITY_INPUT = enum.auto()
    HAS_DUPLICATED_AVAILABILITY_INPUT = enum.auto()
    # tests for RemovedAvailabilityCalendarReference
    HAS_NO_ROLLBACK_SELECTED = enum.auto()
    HAS_ROLLBACK_SELECTED_AND_CORRECT_SPACE_ID = enum.auto()
    HAS_ROLLBACK_SELECTED_AND_SPACE_ID_WITHOUT_REL = enum.auto()
    HAS_ROLLBACK_SELECTED_AND_NO_SPACE_ID = enum.auto()
    HAS_NO_CALENDAR = enum.auto()


@pytest.mark.asyncio
class TestCreatedAvailabilityCalendarReference:
    @staticmethod
    async def _get_spaces_availability_protocol(conn, test_case):
        if (
            test_case
            == AvailabilityCalendarReferenceTestCase.HAS_NO_AVAILABILITY_INPUT
        ):
            return SpacesAvailabilityProtocol(spaces_availability=[])

        availability = await conn.fetch(
            """
            select  sa.* from space_availability sa order by random() limit 2;
            """,
        )
        assert availability
        return SpacesAvailabilityProtocol(
            spaces_availability=[
                SpaceAvailability(**event) for event in availability
            ]
        )

    @staticmethod
    async def _get_calendar_protocol(conn):
        space_calendar_access = await conn.fetchrow(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            values(
                (select account_id from account order by random() limit 1),
                (select space_id from "space" order by random() limit 1),
                $1, $2, $3, now(), $4, 'google'
            )
            returning *;
            """,
            DUMMY_CALENDAR_PROFILE_ID,
            DUMMY_CALENDAR_ACCESS_TOKEN,
            DUMMY_CALENDAR_REFRESH_TOKEN,
            DUMMY_CALENDAR_PROVIDER_NAME,
        )
        assert space_calendar_access

        calendar = await conn.fetchrow(
            """
            insert into space_calendar(space_id, calendar_id, space_calendar_access_id, calendar_name)
            select $1, $2, $3, 'Test calendar'
            returning *;
            """,
            space_calendar_access['space_id'],
            DUMMY_CALENDAR_ID,
            space_calendar_access['space_calendar_access_id'],
        )
        assert calendar
        calendar = dict(calendar)
        calendar['calendar_deleted'] = calendar['is_deleted']
        calendar['profile_id'] = space_calendar_access['profile_id']
        return CalendarProtocol(
            calendar=CalendarModel.model_validate(calendar)
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            AvailabilityCalendarReferenceTestCase.HAS_AVAILABILITY_INPUT,
            AvailabilityCalendarReferenceTestCase.HAS_NO_AVAILABILITY_INPUT,
            AvailabilityCalendarReferenceTestCase.HAS_DUPLICATED_AVAILABILITY_INPUT,
        ],
    )
    async def test_created_availability_calendar_reference(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'rel_space_availability_calendar')

        store = CreatedAvailabilityCalendarReference()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        calendar_protocol = await self._get_calendar_protocol(conn)
        store.input(calendar_protocol)
        assert not store.is_active()

        spaces_availability_protocol = (
            await self._get_spaces_availability_protocol(conn, test_case)
        )
        store.input(spaces_availability_protocol)
        assert store.is_active()

        if (
            test_case
            == AvailabilityCalendarReferenceTestCase.HAS_DUPLICATED_AVAILABILITY_INPUT
        ):
            await conn.execute(
                """
                insert into rel_space_availability_calendar(space_availability_id, calendar_id)
                select $1, $2;
                """,
                spaces_availability_protocol.spaces_availability[
                    0
                ].space_availability_id,
                DUMMY_CALENDAR_ID,
            )

        result = await store.output()
        assert isinstance(result, SpacesAvailabilityProtocol)
        assert len(result.spaces_availability) == len(
            spaces_availability_protocol.spaces_availability
        )
        assert sorted(
            record.space_availability_id
            for record in result.spaces_availability
        ) == (
            sorted(
                record.space_availability_id
                for record in spaces_availability_protocol.spaces_availability
            )
        )


@pytest.mark.asyncio
class TestRemovedAvailabilityCalendarReference:
    @staticmethod
    async def _get_calendar_protocol(conn, test_case, space_id):
        if test_case == AvailabilityCalendarReferenceTestCase.HAS_NO_CALENDAR:
            return CalendarProtocol(calendar=None)

        if not space_id:
            space_id = await conn.fetchval(
                """
                select space_id from "space" order by random() limit 1;
                """
            )

        space_calendar_access = await conn.fetchrow(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            values(
                (select account_id from account order by random() limit 1),
                $1, $2, $3, $4, now(), $5, 'google'
            )
            returning *;
            """,
            space_id,
            DUMMY_CALENDAR_PROFILE_ID,
            DUMMY_CALENDAR_ACCESS_TOKEN,
            DUMMY_CALENDAR_REFRESH_TOKEN,
            DUMMY_CALENDAR_PROVIDER_NAME,
        )
        assert space_calendar_access

        calendar = await conn.fetchrow(
            """
            insert into space_calendar(space_id, calendar_id, space_calendar_access_id, calendar_name)
            select $1, $2, $3, 'Test calendar'
            returning *;
            """,
            space_calendar_access['space_id'],
            DUMMY_CALENDAR_ID,
            space_calendar_access['space_calendar_access_id'],
        )
        assert calendar
        calendar = dict(calendar)
        calendar['calendar_deleted'] = calendar['is_deleted']
        calendar['profile_id'] = space_calendar_access['profile_id']
        return CalendarProtocol(
            calendar=CalendarModel.model_validate(calendar)
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            AvailabilityCalendarReferenceTestCase.HAS_NO_ROLLBACK_SELECTED,
            AvailabilityCalendarReferenceTestCase.HAS_ROLLBACK_SELECTED_AND_CORRECT_SPACE_ID,
            AvailabilityCalendarReferenceTestCase.HAS_ROLLBACK_SELECTED_AND_SPACE_ID_WITHOUT_REL,
            AvailabilityCalendarReferenceTestCase.HAS_ROLLBACK_SELECTED_AND_NO_SPACE_ID,
            AvailabilityCalendarReferenceTestCase.HAS_NO_CALENDAR,
        ],
    )
    async def test_removed_availability_calendar_reference(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'rel_space_availability_calendar')
        await conn.execute("""delete from space_calendar_access;""")

        # get space ID
        space = await conn.fetchrow(
            """
            select  s.space_id, sa.space_availability_id
            from    "space" s
            join    space_availability sa on s.space_id = sa.space_id
            order by random()
            limit   1;
            """
        )
        assert space
        space_id = (
            space['space_id']
            if test_case
            != AvailabilityCalendarReferenceTestCase.HAS_ROLLBACK_SELECTED_AND_SPACE_ID_WITHOUT_REL
            else None
        )
        space_availability_id = space['space_availability_id']

        store = RemovedAvailabilityCalendarReference()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        calendar_protocol = await self._get_calendar_protocol(
            conn, test_case, space_id
        )
        store.input(calendar_protocol)
        assert not store.is_active()

        extracted_calendar_request_fields_protocol = ExtractedCalendarRequestFieldsProtocol(
            calendar_request_fields=CalendarRequestFields.model_validate(
                {
                    'space_id': space_id
                    if test_case
                    != AvailabilityCalendarReferenceTestCase.HAS_ROLLBACK_SELECTED_AND_NO_SPACE_ID
                    else None,
                    'has_rollback_selected': test_case
                    != AvailabilityCalendarReferenceTestCase.HAS_NO_ROLLBACK_SELECTED,
                }
            )
        )
        store.input(extracted_calendar_request_fields_protocol)
        assert store.is_active()

        if test_case != AvailabilityCalendarReferenceTestCase.HAS_NO_CALENDAR:
            # insert rel_space_availability_calendar record
            rel_record = await conn.fetchrow(
                """
                insert into rel_space_availability_calendar(space_availability_id, calendar_id)
                select $1, $2
                returning *;
                """,
                space_availability_id,
                DUMMY_CALENDAR_ID,
            )
            assert rel_record
            assert (
                len(
                    await conn.fetch(
                        """
                    select * from rel_space_availability_calendar;
                    """
                    )
                )
                == 1
            )

        result = await store.output()
        assert isinstance(result, SpacesAvailabilityProtocol)

        rel_records = await conn.fetch(
            """
            select * from rel_space_availability_calendar;
            """
        )

        if test_case in (
            AvailabilityCalendarReferenceTestCase.HAS_NO_ROLLBACK_SELECTED,
            AvailabilityCalendarReferenceTestCase.HAS_ROLLBACK_SELECTED_AND_SPACE_ID_WITHOUT_REL,
            AvailabilityCalendarReferenceTestCase.HAS_ROLLBACK_SELECTED_AND_NO_SPACE_ID,
        ):
            # no records deleted (still 1)
            assert len(rel_records) == 1
        else:
            # rel record is deleted
            assert not rel_records


@pytest.mark.asyncio
class TestExtendedCalendarPermissionsLink:
    @staticmethod
    async def _get_space_protocol(conn):
        space = await conn.fetchrow(
            """
            select  s.*
            from    "space" s
            order   by random()
            limit   1;
            """
        )
        assert space
        return SpaceProtocol(space=SpaceModel(**space))

    async def test_tended_calendar_permissions_link(
        self, mocked_calendar_client, db_protocol_rollback
    ):
        conn = db_protocol_rollback.connection

        store = ExtendedCalendarPermissionsLink()

        calendar_client_protocol = CalendarClientProtocol(
            client=mocked_calendar_client
        )
        store.input(calendar_client_protocol)
        assert not store.is_active()

        space_protocol = await self._get_space_protocol(conn)
        store.input(space_protocol)
        assert not store.is_active()
        space_id = space_protocol.space.space_id

        extracted_calendar_request_fields_protocol = (
            ExtractedCalendarRequestFieldsProtocol(
                calendar_request_fields=CalendarRequestFields.model_validate(
                    {'space_id': space_id}
                )
            )
        )
        store.input(extracted_calendar_request_fields_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, AuthCodeLinkProtocol)
        assert result.auth_code_link


class SpaceCalendarAccessTestCase(enum.Enum):
    HAS_NO_ACCOUNT = enum.auto()
    HAS_NO_BOOKING = enum.auto()
    HAS_NO_SPACE_ID = enum.auto()
    USER_HAS_TOKENS_FOR_SPACE = enum.auto()
    USER_HAS_TOKENS_BUT_FOR_ANOTHER_SPACE = enum.auto()
    MULTIPLE_CALENDARS_BY_BOOKING = enum.auto()
    MULTIPLE_CALENDARS_BY_ACCOUNT = enum.auto()
    MULTIPLE_CALENDARS_BY_SPACE_IDS = enum.auto()


@pytest.mark.asyncio
class TestSingleSpaceCalendarAccess:
    @staticmethod
    async def _get_extracted_calendar_request_fields_protocol(
        conn, test_case, account
    ):
        if test_case in (
            SpaceCalendarAccessTestCase.HAS_NO_ACCOUNT,
            SpaceCalendarAccessTestCase.USER_HAS_TOKENS_BUT_FOR_ANOTHER_SPACE,
        ):
            space_id = await conn.fetchval(
                """
                select space_id from "space" order by random() limit 1;
                """
            )
        else:
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                where   a.account_id = $1
                order by random()
                limit   1;
                """,
                account.account_id,
            )
        assert space_id

        if test_case in (
            SpaceCalendarAccessTestCase.USER_HAS_TOKENS_FOR_SPACE,
        ):
            access = await conn.fetchrow(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                    provider_service
                )
                select $1, $2, $3, $4, $5, now(), $6, 'google'
                returning *;
                """,
                account.account_id,
                space_id,
                DUMMY_CALENDAR_PROFILE_ID,
                DUMMY_CALENDAR_ACCESS_TOKEN,
                DUMMY_CALENDAR_REFRESH_TOKEN,
                DUMMY_CALENDAR_PROVIDER_NAME,
            )
            assert access

        if test_case == SpaceCalendarAccessTestCase.HAS_NO_SPACE_ID:
            space_id = None

        return ExtractedCalendarRequestFieldsProtocol(
            calendar_request_fields=CalendarRequestFields.model_validate(
                {'space_id': space_id}
            )
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            SpaceCalendarAccessTestCase.HAS_NO_ACCOUNT,
            SpaceCalendarAccessTestCase.HAS_NO_SPACE_ID,
            SpaceCalendarAccessTestCase.USER_HAS_TOKENS_FOR_SPACE,
            SpaceCalendarAccessTestCase.USER_HAS_TOKENS_BUT_FOR_ANOTHER_SPACE,
        ],
    )
    async def test_single_space_calendar_access(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_calendar_client,  # conftest fixture
        get_vendor,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        account = (
            get_vendor
            if test_case != SpaceCalendarAccessTestCase.HAS_NO_ACCOUNT
            else None
        )

        req['account'] = account

        store = SingleSpaceCalendarAccess(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_calendar_request_fields_protocol = (
            await self._get_extracted_calendar_request_fields_protocol(
                conn, test_case, account
            )
        )
        store.input(extracted_calendar_request_fields_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SingleSpaceCalendarAccessProtocol)

        if test_case in (
            SpaceCalendarAccessTestCase.HAS_NO_ACCOUNT,
            SpaceCalendarAccessTestCase.HAS_NO_SPACE_ID,
            SpaceCalendarAccessTestCase.USER_HAS_TOKENS_BUT_FOR_ANOTHER_SPACE,
        ):
            if result.access_details:
                assert not result.access_details.space_calendar_access_id
        else:
            assert result.access_details.space_calendar_access_id


@pytest.mark.asyncio
class TestMultipleSpaceCalendarAccess:
    @staticmethod
    async def _get_booking_protocol(conn, test_case):
        # get random booking
        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            order by random()
            limit   1;
            """
        )
        assert booking
        return BookingProtocol(booking=BookingModel(**booking))

    @staticmethod
    async def _get_spaces_availability_protocol(conn, test_case):
        # get random space IDs from availability table
        space_availability = await conn.fetch(
            """
            select  sa.*
            from    space_availability sa
            join    "space" s on sa.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            order by random()
            limit   2;
            """
        )
        assert space_availability
        return SpacesAvailabilityProtocol(
            spaces_availability=[
                SpaceAvailability(**availability)
                for availability in space_availability
            ]
        )

    @staticmethod
    async def _prepare_calendar_access(
        conn,
        test_case,
        booking=None,
        account=None,
        space_availability_ids=None,
    ):
        if test_case in (
            SpaceCalendarAccessTestCase.MULTIPLE_CALENDARS_BY_BOOKING,
        ):
            # add a team member
            team_member_id = await conn.fetchval(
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
                    (
                        select  o.organisation_id
                        from    organisation o
                        join    booking b on o.organisation_id = b.organisation_id
                        where   b.booking_id = $1
                        limit   1
                    ),
                    2
                )
                returning account_id;
                """,
                booking.booking_id,
            )
            assert team_member_id

            access = await conn.fetch(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                    provider_service
                )
                values(
                    (
                        select  a.account_id
                        from    account a
                        join    account_organisation_role aor on a.account_id = aor.account_id
                        join    organisation o on aor.organisation_id = o.organisation_id
                        join    booking b2 on o.organisation_id = b2.organisation_id
                        where   b2.booking_id = $1 and aor.role_id = 1
                        limit   1
                    ),
                    (
                        select  s.space_id
                        from    "space" s
                        join    booking b on s.space_id = b.space_id
                        where   b.booking_id = $1
                        limit   1
                    ),
                    $2, $3, $4, now(), $5, 'google'
                ),
                (
                    $6,
                    (
                        select  s.space_id
                        from    "space" s
                        join    booking b on s.space_id = b.space_id
                        where   b.booking_id = $1
                        limit   1
                    ),
                    $2, $3, $4, now(), $5, 'google'
                )
                returning *;
                """,
                booking.booking_id,
                DUMMY_CALENDAR_PROFILE_ID,
                DUMMY_CALENDAR_ACCESS_TOKEN,
                DUMMY_CALENDAR_REFRESH_TOKEN,
                DUMMY_CALENDAR_PROVIDER_NAME,
                team_member_id,
            )
            assert access
        elif test_case in (
            SpaceCalendarAccessTestCase.MULTIPLE_CALENDARS_BY_ACCOUNT,
        ):
            # add a team member
            team_member_id = await conn.fetchval(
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
                    (
                        select  o.organisation_id
                        from    organisation o
                        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                        where   aor.account_id = $1
                        limit   1
                    ),
                    2
                )
                returning account_id;
                """,
                account.account_id,
            )
            assert team_member_id

            # get space ID related to the organisation
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                where   a.account_id = $1
                order by random()
                limit   1;
                """,
                account.account_id,
            )
            assert space_id

            access = await conn.fetch(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                    provider_service
                )
                values(
                    $1, $2, $3, $4, $5, now(), $6, 'google'
                ),
                (
                    $7, $2, $3, $4, $5, now(), $6, 'google'
                )
                returning *;
                """,
                account.account_id,
                space_id,
                DUMMY_CALENDAR_PROFILE_ID,
                DUMMY_CALENDAR_ACCESS_TOKEN,
                DUMMY_CALENDAR_REFRESH_TOKEN,
                DUMMY_CALENDAR_PROVIDER_NAME,
                team_member_id,
            )
            assert access
        elif test_case in (
            SpaceCalendarAccessTestCase.MULTIPLE_CALENDARS_BY_SPACE_IDS,
        ):
            for space_id in space_availability_ids:
                access = await conn.fetch(
                    """
                    insert into space_calendar_access(
                        account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                        provider_service
                    )
                    values(
                        (
                            select  a.account_id
                            from    account a
                            join    account_organisation_role aor on a.account_id = aor.account_id
                            join    organisation o on aor.organisation_id = o.organisation_id
                            join    venue v on o.organisation_id = v.organisation_id
                            join    "space" s on v.venue_id = s.venue_id
                            where   s.space_id = $1
                            limit   1
                        ), $1, $2, $3, $4, now(), $5, 'google'
                    )
                    returning *;
                    """,
                    space_id,
                    DUMMY_CALENDAR_PROFILE_ID,
                    DUMMY_CALENDAR_ACCESS_TOKEN,
                    DUMMY_CALENDAR_REFRESH_TOKEN,
                    DUMMY_CALENDAR_PROVIDER_NAME,
                )
                assert access

    @pytest.mark.parametrize(
        'test_case',
        [
            SpaceCalendarAccessTestCase.MULTIPLE_CALENDARS_BY_BOOKING,
            SpaceCalendarAccessTestCase.MULTIPLE_CALENDARS_BY_ACCOUNT,
            SpaceCalendarAccessTestCase.MULTIPLE_CALENDARS_BY_SPACE_IDS,
            SpaceCalendarAccessTestCase.HAS_NO_ACCOUNT,
            SpaceCalendarAccessTestCase.HAS_NO_BOOKING,
            SpaceCalendarAccessTestCase.HAS_NO_SPACE_ID,
        ],
    )
    async def test_multiple_space_calendar_access(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_calendar_client,  # conftest fixture
        get_vendor,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = MultipleSpaceCalendarAccess()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        account = None
        booking = None
        space_availability_ids = []

        if test_case in (
            SpaceCalendarAccessTestCase.MULTIPLE_CALENDARS_BY_BOOKING,
            SpaceCalendarAccessTestCase.HAS_NO_BOOKING,
        ):
            booking_protocol = await self._get_booking_protocol(
                conn, test_case
            )
            store.input(booking_protocol)
            booking = (
                booking_protocol.booking
                if test_case != SpaceCalendarAccessTestCase.HAS_NO_BOOKING
                else booking
            )
        elif test_case in (
            SpaceCalendarAccessTestCase.MULTIPLE_CALENDARS_BY_ACCOUNT,
            SpaceCalendarAccessTestCase.HAS_NO_ACCOUNT,
        ):
            account_protocol = AccountProtocol(
                account=get_vendor
                if test_case != SpaceCalendarAccessTestCase.HAS_NO_ACCOUNT
                else account
            )
            store.input(account_protocol)
            account = get_vendor
        elif test_case in (
            SpaceCalendarAccessTestCase.MULTIPLE_CALENDARS_BY_SPACE_IDS,
            SpaceCalendarAccessTestCase.HAS_NO_SPACE_ID,
        ):
            spaces_availability_protocol = (
                await self._get_spaces_availability_protocol(conn, test_case)
            )
            store.input(spaces_availability_protocol)
            space_availability_ids = (
                [
                    availability.space_id
                    for availability in spaces_availability_protocol.spaces_availability
                ]
                if test_case != SpaceCalendarAccessTestCase.HAS_NO_SPACE_ID
                else space_availability_ids
            )
        assert store.is_active()

        await self._prepare_calendar_access(
            conn, test_case, booking, account, space_availability_ids
        )

        result = await store.output()
        assert isinstance(result, MultipleSpaceCalendarAccessProtocol)

        if test_case in (
            SpaceCalendarAccessTestCase.MULTIPLE_CALENDARS_BY_BOOKING,
            SpaceCalendarAccessTestCase.MULTIPLE_CALENDARS_BY_ACCOUNT,
            SpaceCalendarAccessTestCase.MULTIPLE_CALENDARS_BY_SPACE_IDS,
        ):
            assert len(result.access_details) == 2
        else:
            assert not result.access_details


class BookingToMultipleCalendarsTestCase(enum.Enum):
    HAS_NO_BOOKING = enum.auto()
    HAS_NO_CALENDARS = enum.auto()
    HAS_NO_CLIENTS = enum.auto()
    CLIENT_HAS_NO_MATCHING_CALENDAR = enum.auto()
    HAPPY_PATH = enum.auto()
    BOOKING_IN_CHANGE_REQUEST_MODE = enum.auto()


@pytest.mark.asyncio
class TestBookingToMultipleCalendars:
    @staticmethod
    async def _get_calendars_protocol(conn, test_case, booking):
        calendars = []

        if test_case == BookingToMultipleCalendarsTestCase.HAS_NO_CALENDARS:
            return CalendarsProtocol(calendars=calendars)

        if booking:
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    booking b on s.space_id = b.space_id
                where   b.booking_id = $1;
                """,
                booking.booking_id,
            )
        else:
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                order by random()
                limit   1;
                """
            )
        assert space_id

        # create calendars
        access = await conn.fetch(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            values(
                (select account_id from account order by random() limit 1),
                $1, $2, $3, $4, now(), $5, 'google'
            ),
            (
                (select account_id from account order by random() limit 1),
                $1, $2, $3, $4, now(), $5, 'google'
            )
            returning *;
            """,
            space_id,
            DUMMY_CALENDAR_PROFILE_ID,
            DUMMY_CALENDAR_ACCESS_TOKEN,
            DUMMY_CALENDAR_REFRESH_TOKEN,
            DUMMY_CALENDAR_PROVIDER_NAME,
        )
        assert access

        for i, calendar_access in enumerate(access, start=1):
            calendar = await conn.fetchrow(
                """
                insert into space_calendar(space_id, calendar_id, space_calendar_access_id, calendar_name)
                select $1, $2, $3, 'Test calendar'
                returning *
                """,
                calendar_access['space_id'],
                DUMMY_CALENDAR_ID + str(i),
                calendar_access['space_calendar_access_id'],
            )
            assert calendar
            calendar = dict(calendar)
            calendar['calendar_deleted'] = calendar['is_deleted']
            calendar['profile_id'] = calendar_access['profile_id']
            calendar['profile_locale'] = LocaleType.NL.value
            calendar = CalendarModel.model_validate(calendar)
            calendars.append(calendar)

        if (
            test_case
            == BookingToMultipleCalendarsTestCase.CLIENT_HAS_NO_MATCHING_CALENDAR
        ):
            calendars[1].calendar_id += '1'

        return CalendarsProtocol(calendars=calendars)

    @staticmethod
    async def _get_booking_protocol(conn, test_case):
        if test_case == BookingToMultipleCalendarsTestCase.HAS_NO_BOOKING:
            return BookingProtocol(booking=None)

        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            join    "order" o2 on b.booking_id = o2.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            where   oi.order_item_type = 'SERVICE'::bookingorderitemtypes
            order by random()
            limit   1;
            """
        )
        assert booking
        booking_model = BookingModel(**booking)

        if (
            test_case
            == BookingToMultipleCalendarsTestCase.BOOKING_IN_CHANGE_REQUEST_MODE
        ):
            booking_model.origin_id = 1
        return BookingProtocol(booking=booking_model)

    @pytest.mark.parametrize(
        'test_case',
        [
            BookingToMultipleCalendarsTestCase.HAS_NO_BOOKING,
            BookingToMultipleCalendarsTestCase.HAS_NO_CALENDARS,
            BookingToMultipleCalendarsTestCase.HAS_NO_CLIENTS,
            BookingToMultipleCalendarsTestCase.BOOKING_IN_CHANGE_REQUEST_MODE,
            BookingToMultipleCalendarsTestCase.CLIENT_HAS_NO_MATCHING_CALENDAR,
            BookingToMultipleCalendarsTestCase.HAPPY_PATH,
        ],
    )
    async def test_booking_to_multiple_calendars(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        account_protocol,  # conftest fixture
        mocked_calendar_client,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        store = BookingToMultipleCalendars()

        calendar_clients_protocol = CalendarClientsProtocol(
            clients=[
                MultipleCalendarClientsModel.model_validate(
                    {
                        'client': mocked_calendar_client,
                        'calendar_id': DUMMY_CALENDAR_ID + str(i),
                    }
                )
                for i in range(1, 3)
            ]
            if test_case != BookingToMultipleCalendarsTestCase.HAS_NO_CLIENTS
            else []
        )
        store.input(calendar_clients_protocol)
        assert not store.is_active()

        booking_protocol = await self._get_booking_protocol(conn, test_case)
        store.input(booking_protocol)
        assert not store.is_active()
        booking = booking_protocol.booking

        calendars_protocol = await self._get_calendars_protocol(
            conn, test_case, booking
        )
        store.input(calendars_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CalendarEventsProtocol)

        if test_case in (
            BookingToMultipleCalendarsTestCase.HAS_NO_BOOKING,
            BookingToMultipleCalendarsTestCase.HAS_NO_CALENDARS,
            BookingToMultipleCalendarsTestCase.HAS_NO_CLIENTS,
        ):
            assert not result.calendar_events
        elif (
            test_case
            == BookingToMultipleCalendarsTestCase.CLIENT_HAS_NO_MATCHING_CALENDAR
        ):
            assert len(result.calendar_events) == 1
        else:
            assert len(result.calendar_events) == 2


class UpdatedCalendarAvailabilityEventsTestCase(enum.Enum):
    HAS_NO_CALENDAR_EVENTS = enum.auto()
    HAS_NO_PENDING_FOR_UPDATE_EVENTS_DELETED_EVENT = enum.auto()
    HAS_NO_PENDING_FOR_UPDATE_EVENTS_CREATED_EVENT = enum.auto()
    HAS_NO_PENDING_FOR_UPDATE_EVENTS_NO_EVENT_ID = enum.auto()
    HAS_NO_PENDING_FOR_UPDATE_EVENTS_EVENT_ID_IS_NOT_DIGIT = enum.auto()
    EVENTS_UPDATED_BY_EVENT_UID = enum.auto()
    EVENTS_UPDATED_BY_EVENT_ID = enum.auto()
    UPDATED_EVENT_HAS_CONFLICT = enum.auto()


@pytest.mark.asyncio
class TestUpdatedCalendarAvailabilityEvents:
    @staticmethod
    def _get_calendar_events_protocol(test_case, space_availability_id):
        if (
            test_case
            == UpdatedCalendarAvailabilityEventsTestCase.HAS_NO_CALENDAR_EVENTS
        ):
            return CalendarEventsProtocol(calendar_events=[])

        created = datetime.now(tz=pytz.UTC)

        event_id = str(space_availability_id)
        if test_case in (
            UpdatedCalendarAvailabilityEventsTestCase.HAS_NO_PENDING_FOR_UPDATE_EVENTS_NO_EVENT_ID,
            UpdatedCalendarAvailabilityEventsTestCase.EVENTS_UPDATED_BY_EVENT_UID,
            UpdatedCalendarAvailabilityEventsTestCase.UPDATED_EVENT_HAS_CONFLICT,
        ):
            event_id = None
        elif (
            test_case
            == UpdatedCalendarAvailabilityEventsTestCase.HAS_NO_PENDING_FOR_UPDATE_EVENTS_EVENT_ID_IS_NOT_DIGIT
        ):
            event_id = 'id'

        event = {
            'calendar_id': DUMMY_CALENDAR_ID,
            'event_id': event_id,
            'event_uid': None
            if test_case
            == UpdatedCalendarAvailabilityEventsTestCase.HAS_NO_PENDING_FOR_UPDATE_EVENTS_NO_EVENT_ID
            else DUMMY_CALENDAR_EVENT_UID,
            'summary': None,
            'description': None,
            'start': created,
            'end': created + timedelta(minutes=30),
            'deleted': test_case
            == UpdatedCalendarAvailabilityEventsTestCase.HAS_NO_PENDING_FOR_UPDATE_EVENTS_DELETED_EVENT,
            'created': created,
            'updated': created
            if test_case
            == UpdatedCalendarAvailabilityEventsTestCase.HAS_NO_PENDING_FOR_UPDATE_EVENTS_CREATED_EVENT
            else created + timedelta(minutes=1),
            'attendees': None,
        }

        return CalendarEventsProtocol(
            calendar_events=[CalendarEventModel.model_validate(event)]
        )

    @staticmethod
    async def _get_spaces_availability_protocol(conn, test_case, space_id):
        if (
            test_case
            == UpdatedCalendarAvailabilityEventsTestCase.UPDATED_EVENT_HAS_CONFLICT
        ):
            space_availability = await conn.fetch(
                """
                select  sa.*
                from    space_availability sa
                join    "space" s on sa.space_id = s.space_id
                where   s.space_id = $1
                order by random()
                limit   2;
                """,
                space_id,
            )
        else:
            # get random space IDs from availability table
            space_availability = await conn.fetch(
                """
                select  sa.*
                from    space_availability sa
                join    "space" s on sa.space_id = s.space_id
                where   s.space_id != $1
                order by random()
                limit   2;
                """,
                space_id,
            )
        assert space_availability
        return SpacesAvailabilityProtocol(
            spaces_availability=[
                SpaceAvailability(**availability)
                for availability in space_availability
            ]
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            UpdatedCalendarAvailabilityEventsTestCase.HAS_NO_CALENDAR_EVENTS,
            UpdatedCalendarAvailabilityEventsTestCase.HAS_NO_PENDING_FOR_UPDATE_EVENTS_DELETED_EVENT,
            UpdatedCalendarAvailabilityEventsTestCase.HAS_NO_PENDING_FOR_UPDATE_EVENTS_CREATED_EVENT,
            UpdatedCalendarAvailabilityEventsTestCase.HAS_NO_PENDING_FOR_UPDATE_EVENTS_NO_EVENT_ID,
            UpdatedCalendarAvailabilityEventsTestCase.EVENTS_UPDATED_BY_EVENT_UID,
            UpdatedCalendarAvailabilityEventsTestCase.EVENTS_UPDATED_BY_EVENT_ID,
            UpdatedCalendarAvailabilityEventsTestCase.UPDATED_EVENT_HAS_CONFLICT,
        ],
    )
    async def test_updated_calendar_availability_events(
        self,
        db_protocol_rollback,
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = UpdatedCalendarAvailabilityEvents()

        # insert space availability record
        access = await conn.fetchrow(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            values(
                (select account_id from account order by random() limit 1),
                (
                    select  s.space_id
                    from    "space" s
                    join    space_availability sa on s.space_id = sa.space_id
                    order by random()
                    limit 1
                ),
                $1, $2, $3, now(), $4, 'google'
            )
            returning *;
            """,
            DUMMY_CALENDAR_PROFILE_ID,
            DUMMY_CALENDAR_ACCESS_TOKEN,
            DUMMY_CALENDAR_REFRESH_TOKEN,
            DUMMY_CALENDAR_PROVIDER_NAME,
        )
        assert access
        calendar = await conn.fetchrow(
            """
            insert into space_calendar(space_id, calendar_id, space_calendar_access_id, calendar_name)
            select $1, $2, $3, 'Test calendar'
            returning *;
            """,
            access['space_id'],
            DUMMY_CALENDAR_ID,
            access['space_calendar_access_id'],
        )
        assert calendar
        existing_space_availability = await conn.fetchrow(
            """
            insert into space_availability(space_id, slot_from, slot_to, is_opened, calendar_event_uid, calendar_id)
            values(
                $1,
                now(),
                now() + interval '30 minutes',
                false,
                $2,
                $3
            )
            returning *;
            """,
            calendar['space_id'],
            DUMMY_CALENDAR_EVENT_UID,
            DUMMY_CALENDAR_ID,
        )
        assert existing_space_availability
        existing_availability_start = existing_space_availability['slot_from']
        existing_availability_end = existing_space_availability['slot_to']

        store.input(db_protocol_rollback)
        assert not store.is_active()

        calendar_events_protocol = self._get_calendar_events_protocol(
            test_case, existing_space_availability['space_availability_id']
        )
        store.input(calendar_events_protocol)
        assert not store.is_active()

        spaces_availability_protocol = (
            await self._get_spaces_availability_protocol(
                conn, test_case, access['space_id']
            )
        )
        store.input(spaces_availability_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpacesAvailabilityProtocol)

        if test_case in (
            UpdatedCalendarAvailabilityEventsTestCase.HAS_NO_CALENDAR_EVENTS,
            UpdatedCalendarAvailabilityEventsTestCase.HAS_NO_PENDING_FOR_UPDATE_EVENTS_DELETED_EVENT,
            UpdatedCalendarAvailabilityEventsTestCase.HAS_NO_PENDING_FOR_UPDATE_EVENTS_CREATED_EVENT,
            UpdatedCalendarAvailabilityEventsTestCase.HAS_NO_PENDING_FOR_UPDATE_EVENTS_NO_EVENT_ID,
            UpdatedCalendarAvailabilityEventsTestCase.UPDATED_EVENT_HAS_CONFLICT,
        ):
            assert not result.spaces_availability
        elif test_case in (
            UpdatedCalendarAvailabilityEventsTestCase.EVENTS_UPDATED_BY_EVENT_UID,
            UpdatedCalendarAvailabilityEventsTestCase.EVENTS_UPDATED_BY_EVENT_ID,
        ):
            assert len(result.spaces_availability) == 1
            updated_availability = result.spaces_availability[0]
            assert updated_availability.calendar_id == DUMMY_CALENDAR_ID
            assert (
                updated_availability.calendar_event_uid
                == DUMMY_CALENDAR_EVENT_UID
            )
            assert (
                updated_availability.slot_from != existing_availability_start
            )
            assert updated_availability.slot_from == int(
                calendar_events_protocol.calendar_events[0].start.timestamp()
            )
            assert updated_availability.slot_to != existing_availability_end
            assert updated_availability.slot_to == int(
                calendar_events_protocol.calendar_events[0].end.timestamp()
            )


@pytest.mark.asyncio
@pytest.mark.parametrize('has_token', [True, False])
async def test_cipher_functions(has_token):
    token = DUMMY_CALENDAR_ACCESS_TOKEN if has_token else None

    encrypted_token = cipher_token(token)
    decrypted_token = decipher_token(encrypted_token)

    assert decrypted_token == token


@pytest.mark.asyncio
class TestSpacesCalendarData:
    async def test_spaces_calendar_data_venue(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        store = SpacesCalendarData()
        now = datetime.now()

        # test data
        data = await conn.fetchrow(
            """
            select  v.venue_id
            from    venue v
            join    "space" s on v.venue_id = s.venue_id
            join    space_availability sa on s.space_id = sa.space_id
            where   extract(month from sa.slot_from at time zone get_timezone()) = $1
            order by random()
            limit   1;
            """,
            now.month,
        )
        assert data
        venue_id = data['venue_id']

        store.input(db_protocol_rollback)
        assert not store.is_active()

        store.input(ExtractedBookingEditModeProtocol(booking_edit_mode=None))
        assert not store.is_active()

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()

        extracted_space_ids_protocol = ExtractedSpaceIdsProtocol(
            space_ids=[]
        )  # empty
        store.input(extracted_space_ids_protocol)
        assert not store.is_active()

        extracted_calendar_data_protocol = ExtractedCalendarDataProtocol(
            year=datetime.now().year,
            months=[datetime.now().month],
            week=None,
        )
        store.input(extracted_calendar_data_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpacesCalendarDataProtocol)
        assert result.calendar_data

        # check generated days are correct
        days = [day.day for day in result.calendar_data]
        prev_month_days = days[:10]  # 10 days of the previous month
        next_month_days = days[-11:]  # 11 days of the next month
        current_month_days = days[11:-11]
        for day in prev_month_days:
            assert (
                str(now.month - 1).zfill(2) if now.month > 1 else '12'
            ) == day.split('-')[1]
        for day in next_month_days:
            assert (
                str(now.month + 1).zfill(2) if now.month < 12 else '01'
            ) == day.split('-')[1]
        for day in current_month_days:
            assert str(now.month).zfill(2) == day.split('-')[1]

        for day in result.calendar_data:
            assert day.day
            # Date to check in date format:
            check_date = datetime.strptime(day.day, '%Y-%m-%d').date()
            # Current week number:
            curr_week = f'{date.today():%V}'
            # Current month number
            curr_month = date.today().month
            # check 'is_in_current_week' is correct
            assert day.is_in_current_week == (f'{check_date:%V}' == curr_week)
            # check 'is_in_another_month' is correct
            assert day.is_in_another_month == (check_date.month != curr_month)
            # check 'is_today' is correct
            assert day.is_today == (check_date == date.today())
            # check 'is_venue_working_day' is correct
            assert day.is_venue_working_day == (
                check_date.isoweekday()
                in (
                    await conn.fetchval(
                        """
                        select  array_agg(wt.week_day)
                        from    working_time wt
                        where   wt.venue_id = $1;
                        """,
                        venue_id,
                    )
                )
            )
            # check 'is_day_partially_closed' is correct
            assert day.is_day_partially_closed == (
                day.day
                in (
                    await conn.fetchval(
                        """
                        select 	array_agg(to_char(sa.slot_from at time zone get_timezone(), 'YYYY-MM-DD'))
                        from	space_availability sa
                        join	"space" s on s.space_id = sa.space_id
                        join	venue v on v.venue_id = s.venue_id
                        where   sa.is_opened is false
                        and     v.venue_id = $1;
                        """,
                        venue_id,
                    )
                    or []
                )
            )

    async def test_spaces_calendar_data_space(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        store = SpacesCalendarData()

        # test data
        data = await conn.fetchrow(
            """
            select  s.space_id
            from    "space" s
            order by random()
            limit   1;
            """
        )
        assert data
        space_id = data['space_id']

        store.input(db_protocol_rollback)
        assert not store.is_active()

        store.input(ExtractedBookingEditModeProtocol(booking_edit_mode=None))
        assert not store.is_active()

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=None
        )  # empty
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()

        extracted_space_ids_protocol = ExtractedSpaceIdsProtocol(
            space_ids=[space_id]
        )
        store.input(extracted_space_ids_protocol)
        assert not store.is_active()

        extracted_calendar_data_protocol = ExtractedCalendarDataProtocol(
            year=datetime.now().year,
            months=[datetime.now().month],
            week=None,
        )
        store.input(extracted_calendar_data_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpacesCalendarDataProtocol)
        assert result.calendar_data

    async def test_spaces_calendar_data_has_availability(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        store = SpacesCalendarData()

        # test data
        data = await conn.fetchrow(
            """
            select  s.space_id
            from    "space" s
            join    space_availability sa on s.space_id = sa.space_id
            where   extract(month from sa.slot_from) = $1
            order by random()
            limit   1;
            """,
            datetime.now().month,
        )
        assert data
        space_id = data['space_id']

        store.input(db_protocol_rollback)
        assert not store.is_active()

        store.input(ExtractedBookingEditModeProtocol(booking_edit_mode=None))
        assert not store.is_active()

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=None
        )  # empty
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()

        extracted_space_ids_protocol = ExtractedSpaceIdsProtocol(
            space_ids=[space_id]
        )
        store.input(extracted_space_ids_protocol)
        assert not store.is_active()

        extracted_calendar_data_protocol = ExtractedCalendarDataProtocol(
            year=datetime.now().year,
            months=[datetime.now().month],
            week=None,
        )
        store.input(extracted_calendar_data_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpacesCalendarDataProtocol)
        assert result.calendar_data
        availabilities = list(
            itertools.chain(
                *[
                    day.space_availability
                    for day in result.calendar_data
                    if day.space_availability
                ]
            )
        )
        assert availabilities

        for availability in availabilities:
            assert availability.space_id == space_id
            assert availability.slot_from in (
                await conn.fetchval(
                    """
                    select  array_agg(to_char(sa.slot_from at time zone get_timezone(), 'YYYY-MM-DD HH24:MI'))
                    from    space_availability sa
                    join    "space" s on sa.space_id = s.space_id
                    where   s.space_id = $1
                    and     extract(month from sa.slot_from) = $2
                    or      extract(month from sa.slot_from) = $3
                    or      extract(month from sa.slot_from) = $4;
                    """,
                    space_id,
                    datetime.now().month,
                    datetime.now().month - 1
                    if datetime.now().month > 2
                    else 12,
                    datetime.now().month + 1
                    if datetime.now().month < 12
                    else 1,
                )
            )
            assert availability.slot_to in (
                await conn.fetchval(
                    """
                    select  array_agg(to_char(sa.slot_to at time zone get_timezone(), 'YYYY-MM-DD HH24:MI'))
                    from    space_availability sa
                    join    "space" s on sa.space_id = s.space_id
                    where   s.space_id = $1
                    and     extract(month from sa.slot_to) = $2
                    or      extract(month from sa.slot_to) = $3
                    or      extract(month from sa.slot_to) = $4;
                    """,
                    space_id,
                    datetime.now().month,
                    datetime.now().month - 1
                    if datetime.now().month > 2
                    else 12,
                    datetime.now().month + 1
                    if datetime.now().month < 12
                    else 1,
                )
            )
            assert availability.closed_labels
            start_time = availability.slot_from.split(' ')[1]
            start_hour = start_time.split(':')[0]
            start_minute = start_time.split(':')[1]
            start_label = int(start_hour) * 60 + int(start_minute)
            end_time = availability.slot_to.split(' ')[1]
            end_hour = end_time.split(':')[0]
            end_minute = end_time.split(':')[1]
            end_label = (
                int(end_hour) * 60 + int(end_minute) if end_hour else 1440
            )
            assert availability.closed_labels[0] == start_label
            assert availability.closed_labels[-1] == end_label

    async def test_spaces_calendar_data_has_bookings(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        store = SpacesCalendarData()

        # test data
        data = await conn.fetchrow(
            """
            select  s.space_id, s.space_name, i.image_url as space_image, s.booking_limit
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    booking b on s.space_id = b.space_id
            join    image i on i.entity_id = s.space_id and i.entity_type = 'SPACE'::imageentitytypes and i."order" = 0
            where   extract(month from b.booking_start at time zone get_timezone()) = $1
            order   by random()
            limit   1;
            """,
            datetime.now().month,
        )
        assert data
        space_id = data['space_id']
        space_name = data['space_name']
        space_image = data['space_image']
        booking_limit = data['booking_limit']

        store.input(db_protocol_rollback)
        assert not store.is_active()

        store.input(ExtractedBookingEditModeProtocol(booking_edit_mode=None))
        assert not store.is_active()

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=None
        )  # empty
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()

        extracted_space_ids_protocol = ExtractedSpaceIdsProtocol(
            space_ids=[space_id]
        )
        store.input(extracted_space_ids_protocol)
        assert not store.is_active()

        extracted_calendar_data_protocol = ExtractedCalendarDataProtocol(
            year=datetime.now().year,
            months=[datetime.now().month],
            week=None,
        )
        store.input(extracted_calendar_data_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpacesCalendarDataProtocol)
        assert result.calendar_data
        bookings = list(
            itertools.chain(
                *[
                    day.space_bookings
                    for day in result.calendar_data
                    if day.space_bookings
                ]
            )
        )
        assert bookings

        for booking in bookings:
            assert booking.space_id == space_id
            assert booking.space_name == space_name
            assert booking.space_main_image == space_image
            assert booking.booking_limit == booking_limit
            assert booking.booking_id in (
                await conn.fetchval(
                    """
                    select  array_agg(b.booking_id)
                    from    booking b
                    join    "space" s on b.space_id = s.space_id
                    where   s.space_id = $1
                    and     extract(month from b.booking_start at time zone get_timezone()) = $2
                    or      extract(month from b.booking_start at time zone get_timezone()) = $3
                    or      extract(month from b.booking_start at time zone get_timezone()) = $4;
                    """,
                    space_id,
                    datetime.now().month,
                    datetime.now().month - 1
                    if datetime.now().month > 2
                    else 12,
                    datetime.now().month + 1
                    if datetime.now().month < 12
                    else 1,
                )
            )
            assert booking.booking_start in (
                await conn.fetchval(
                    """
                    select  array_agg(to_char(b.booking_start at time zone get_timezone(), 'YYYY-MM-DD HH24:MI'))
                    from    booking b
                    join    "space" s on b.space_id = s.space_id
                    where   s.space_id = $1
                    and     extract(month from b.booking_start at time zone get_timezone()) = $2
                    or      extract(month from b.booking_start at time zone get_timezone()) = $3
                    or      extract(month from b.booking_start at time zone get_timezone()) = $4;
                    """,
                    space_id,
                    datetime.now().month,
                    datetime.now().month - 1
                    if datetime.now().month > 2
                    else 12,
                    datetime.now().month + 1
                    if datetime.now().month < 12
                    else 1,
                )
            )
            assert booking.booking_end in (
                await conn.fetchval(
                    """
                    select  array_agg(to_char(b.booking_end at time zone get_timezone(), 'YYYY-MM-DD HH24:MI'))
                    from    booking b
                    join    "space" s on b.space_id = s.space_id
                    where   s.space_id = $1
                    and     extract(month from b.booking_end at time zone get_timezone()) = $2
                    or      extract(month from b.booking_end at time zone get_timezone()) = $3
                    or      extract(month from b.booking_end at time zone get_timezone()) = $4;
                    """,
                    space_id,
                    datetime.now().month,
                    datetime.now().month - 1
                    if datetime.now().month > 2
                    else 12,
                    datetime.now().month + 1
                    if datetime.now().month < 12
                    else 1,
                )
            )
            assert booking.booking_status
            assert booking.order_state
            assert booking.closed_labels
            start_time = booking.slot_start.split(' ')[1]
            start_hour = start_time.split(':')[0]
            start_minute = start_time.split(':')[1]
            start_label = int(start_hour) * 60 + int(start_minute)
            end_time = booking.slot_end.split(' ')[1]
            end_hour = end_time.split(':')[0]
            end_minute = end_time.split(':')[1]
            end_label = (
                int(end_hour) * 60 + int(end_minute) if end_hour else 1440
            )
            assert booking.closed_labels[0] == start_label
            assert booking.closed_labels[-1] == end_label

    async def test_spaces_calendar_data_in_booking_edit_mode(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        store = SpacesCalendarData()

        # test data
        data = await conn.fetchrow(
            """
            select  s.space_id, b.booking_id
            from    "space" s
            join    booking b on s.space_id = b.space_id
            where   extract(month from b.booking_start at time zone get_timezone()) = $1
            order by random()
            limit   1;
            """,
            datetime.now().month,
        )
        assert data
        space_id = data['space_id']
        booking_id = data['booking_id']

        store.input(db_protocol_rollback)
        assert not store.is_active()

        store.input(
            ExtractedBookingEditModeProtocol(
                booking_edit_mode=BookingEditModeModel.model_validate(
                    {
                        'booking_id': booking_id,
                    }
                )
            )
        )
        assert not store.is_active()

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=None
        )  # empty
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()

        extracted_space_ids_protocol = ExtractedSpaceIdsProtocol(
            space_ids=[space_id]
        )
        store.input(extracted_space_ids_protocol)
        assert not store.is_active()

        extracted_calendar_data_protocol = ExtractedCalendarDataProtocol(
            year=datetime.now().year,
            months=[datetime.now().month],
            week=None,
        )
        store.input(extracted_calendar_data_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpacesCalendarDataProtocol)
        assert result.calendar_data
        bookings = list(
            itertools.chain(
                *[
                    day.space_bookings
                    for day in result.calendar_data
                    if day.space_bookings
                ]
            )
        )
        assert bookings
        assert booking_id not in [booking.booking_id for booking in bookings]


@pytest.mark.asyncio
class TestSavedWebhookPayload:
    @staticmethod
    def _get_calendar_events_protocol(test_case):
        calendar_events = []
        if test_case == 'no_calendar_events':
            return CalendarEventsProtocol(calendar_events=calendar_events)

        event = {
            'calendar_id': DUMMY_CALENDAR_ID,
            'event_uid': DUMMY_CALENDAR_EVENT_UID,
            'summary': None,
            'description': None,
            'start': datetime.now() + timedelta(hours=1),
            'end': datetime.now() + timedelta(hours=2),
            'deleted': False,
            'created': datetime.now(),
            'updated': datetime.now(),
            'attendees': None,
        }

        return CalendarEventsProtocol(
            calendar_events=[CalendarEventModel.model_validate(event)]
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'no_calendar_events',
            'has_calendar_events',
        ],
    )
    async def test_saved_webhook_payload(
        self,
        mocked_aiohttp_request,  # conftest fixture
        test_case,
    ):
        cache = mocked_aiohttp_request.app['redis']

        store = SavedWebhookPayload(request=mocked_aiohttp_request)

        calendar_events_protocol = self._get_calendar_events_protocol(
            test_case
        )
        store.input(calendar_events_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, WebhookPayloadProtocol)
        assert bool(result.calendar_events) == (
            test_case == 'has_calendar_events'
        )
        assert bool(result.is_saved) == (test_case == 'has_calendar_events')

        keys = await cache.keys('*')
        for key in keys:
            assert 'calendar_webhook_payload' in str(key)

        # get all key values from Redis
        for key in keys:
            value = await cache.get(key)
            loaded_events = json.loads(value)
            for event in loaded_events:
                assert event['calendar_id'] == DUMMY_CALENDAR_ID
                assert not event['event_id']
                assert event['event_uid'] == DUMMY_CALENDAR_EVENT_UID
                assert event['start']
                assert event['end']
                assert not event['deleted']
