"""
backend.apps.qc.views
"""

import base64
import contextlib
import enum
import json
import subprocess  # nosec
from distutils.util import strtobool

from aiohttp import web
from buildpg import funcs

from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.booking.models import BookingModel
from backend.apps.qc.commands import Commands
from backend.apps.qc.stream import stream_shell_response
from backend.main import settings
from backend.utils.misc import warm_up_cache

# Setup Route Table
qa_routes = web.RouteTableDef()

# Extract commands
commands = Commands().commands


@qa_routes.get('/qa/info')
async def handle_qa_info(request: web.Request) -> web.Response:
    """
    Endpoint for getting the version info and the list of available endpoints
    """

    response = {
        'version_info': request.app['version_info'],
        'endpoints': [
            {
                'general': [
                    {
                        'endpoint': '/qa/info',
                        'description': 'You are here',
                    },
                    {
                        'endpoint': '/qa/request',
                        'description': 'Reply back with node information and request headers',
                    },
                ]
            },
            {
                'database': [
                    {
                        'endpoint': '/qa/db/reset',
                        'description': 'Reset the database. No mock data and no system tables.',
                    },
                    {
                        'endpoint': '/qa/db/setup',
                        'description': 'Setup database and import system tables.',
                    },
                    {
                        'endpoint': '/qa/db/truncate',
                        'description': 'Clean all tables and start with fresh database entities ID=1.',
                    },
                    {
                        'endpoint': '/qa/db/make_admin',
                        'description': 'Create account record with admin privileges (for tests environment only).',
                    },
                    {
                        'endpoint': '/qa/db/mock',
                        'arguments': {
                            'factor_space_booking': {
                                'type': 'float',
                                'description': 'factor to increase generated SPACE bookings',
                            },
                            'factor_venue_booking': {
                                'type': 'float',
                                'description': 'factor to increase generated VENUE bookings',
                            },
                        },
                        'operator': ['and', 'or'],
                        'description': 'Run mock scripts.',
                    },
                ]
            },
            {
                'mock': [
                    {
                        'endpoint': '/qa/mock',
                        'description': 'Use `true` to mock Google requests or `false` to use real.',
                        'arguments': {
                            'service': {
                                'type': 'string',
                                'options': [
                                    'google',
                                    'kvk',
                                    'chat',
                                    'cronofy',
                                    'deepl',
                                    'images',
                                ],
                            },
                            'enable': {
                                'type': 'string',
                                'options': ['true', 'false'],
                            },
                        },
                    },
                ]
            },
            {
                'query': [
                    {
                        'endpoint': '/qa/query/get_vendor',
                        'description': 'Get valid vendor account.',
                        'arguments': {
                            'venue_count': {
                                'type': 'number',
                                'description': 'Retrieve vendor by given VENUE count.',
                            },
                            'space_count': {
                                'type': 'number',
                                'description': 'Retrieve vendor by given SPACE count.',
                            },
                        },
                        'operator': ['and'],
                    },
                    {
                        'endpoint': '/qa/query/create_coupon',
                        'description': 'Create discount coupon for space, venue or collection.',
                        'arguments': {
                            'space_id': {
                                'type': 'number',
                                'description': 'Space ID to create the coupon for',
                            },
                            'venue_id': {
                                'type': 'number',
                                'description': 'Venue ID to create the coupon for',
                            },
                            'code': {
                                'type': 'string',
                                'description': 'Coupon code',
                            },
                            'discount': {
                                'type': 'number',
                                'description': 'Coupon discount',
                            },
                            'is_multi_use': {
                                'type': 'boolean',
                                'description': 'Is coupon for multi use',
                            },
                            'usage_limit': {
                                'type': 'number',
                                'description': 'Usage limit for the coupon (max 999)',
                            },
                        },
                        'operator': ['and'],
                    },
                    {
                        'endpoint': '/qa/query/make_prospect_space',
                        'description': 'Make the specific space ready for prospect booking requests.',
                        'arguments': {
                            'space_id': {
                                'type': 'number',
                                'description': 'Space ID',
                            },
                        },
                    },
                ]
            },
            {
                'trigger': [
                    {
                        'endpoint': '/qa/trigger/booking',
                        'arguments': {
                            'booking_id': {
                                'type': 'integer',
                                'description': 'Customer booking ID that is used within frontend interface.',
                            },
                            'status': {
                                'type': 'string',
                                'options': ['expired', 'paid', 'passed'],
                            },
                        },
                        'operator': ['or'],
                        'description': (
                            'Endpoint for triggering the booking notifications by setting the booking status.'
                        ),
                    },
                    {
                        'endpoint': '/qa/trigger/payout-check',
                        'description': 'Endpoint for triggering the cron job for payouts check.',
                    },
                    {
                        'endpoint': '/qa/trigger/payout/booking',
                        'arguments': {
                            'booking_id': {
                                'type': 'integer',
                                'description': 'ID of the booking that needs to be paid out.',
                            },
                        },
                        'description': 'Endpoint for triggering the payout process for booking.',
                    },
                    {
                        'endpoint': '/qa/trigger/agenda-sync',
                        'arguments': {
                            'space_id': {
                                'type': 'integer',
                                'description': 'ID of the space.',
                            },
                        },
                        'description': 'Endpoint for triggering the space agenda sync emulation.',
                    },
                    {
                        'endpoint': '/qa/trigger/collection',
                        'arguments': {
                            'venue_id': {
                                'type': 'integer',
                                'description': 'ID of the venue',
                            },
                        },
                        'description': (
                            'Endpoint for triggering the collection feature for the organization with given venue ID.'
                        ),
                    },
                ]
            },
            {
                'account': [
                    {
                        'endpoint': '/qa/account/login',
                        'description': 'Login specific user.',
                        'arguments': {
                            'email': {
                                'type': 'string',
                                'description': 'Get authentication token and refresh token by EMAIL.',
                            },
                            'account_id': {
                                'type': 'number',
                                'description': 'Get authentication token and refresh token by ACCOUNT_ID',
                            },
                        },
                        'operator': ['or'],
                    },
                    {
                        'endpoint': '/qa/account/login/admin',
                        'description': 'Get authentication and refresh tokens of the admin user',
                    },
                    {
                        'endpoint': '/qa/account/validation_token',
                        'description': {
                            'phone': {
                                'type': 'number',
                                'description': (
                                    'Get validation token from Redis by PHONE. '
                                    'Do not add the (+) sign. Backend takes care of this.',
                                ),
                            },
                            'email': {
                                'type': 'string',
                                'description': 'Get validation token from Redis by EMAIL.',
                            },
                        },
                        'operator': ['or'],
                    },
                    {
                        'endpoint': '/qa/account/permissions',
                        'description': 'Change permissions of the user',
                        'arguments': {
                            'allowedCancellation': {
                                'type': 'string',
                                'description': '`true` or `false` to allow or disallow paid bookings cancellation',
                            },
                            'account_id': {
                                'type': 'number',
                                'description': 'User account ID',
                            },
                        },
                        'operator': ['and'],
                    },
                ]
            },
            {
                'redis': [
                    {
                        'endpoint': '/qa/redis/flush_all',
                        'description': 'Completely flush redis. Will remove all tokens, validation keys, etc.',
                    }
                ]
            },
        ],
    }

    return web.json_response(response, status=200)


# General endpoints
@qa_routes.get('/qa/request')
async def handle_qa_request_example(request: web.Request) -> web.Response:
    """
    Endpoint for getting the node information and request headers
    """

    host, port = request.transport.get_extra_info('peername', (None, None))
    response = {
        'node_host': host,
        'node_port': port,
        'headers': dict(request.headers),
    }

    return web.json_response(response)


# Database endpoints
@qa_routes.get('/qa/db/setup')
async def handle_qa_database_setup(request: web.Request) -> web.StreamResponse:
    """
    Endpoint for setting up the database and importing system tables
    """

    return await stream_shell_response(commands['db_setup'], request)


@qa_routes.get('/qa/db/reset')
async def handle_qa_database_reset(request: web.Request) -> web.StreamResponse:
    """
    Endpoint for resetting the database. No mock data and no system tables.
    """

    return await stream_shell_response(commands['db_reset'], request)


@qa_routes.get('/qa/db/truncate')
async def handle_qa_database_truncate(
    request: web.Request,
) -> web.StreamResponse:
    """
    Endpoint for cleaning all tables and starting with fresh database entities ID=1
    """

    return await stream_shell_response(commands['db_truncate'], request)


@qa_routes.get('/qa/db/restore')
async def handle_qa_database_restore(
    request: web.Request,
) -> web.StreamResponse:
    """
    Endpoint for restoring the database from the external source
    """

    return await stream_shell_response(commands['db_restore'], request)


@qa_routes.get('/qa/db/make_admin')
async def handle_qa_query_make_admin(request: web.Request) -> web.Response:
    async with request.app['pool'].acquire() as connection:
        account = await connection.fetchrow_b(
            """
            insert into account(
                email, first_name, last_name, phone, locale, account_state, is_admin, is_subscribed,
                is_pending_update, phone_verified, email_verified
            )
            select  'testadmin@asq.global'
            ,       'Admin'
            ,       'Admin'
            ,       '+380500000000'
            ,       'NL'
            ,       'BOOKER'::accountstates
            ,       true
            ,       false
            ,       false
            ,       false
            ,       false
            returning account_id, email;
            """
        )

    cache = request.app['redis']
    data = await AccountMixin()._account_with_tokens(cache, dict(account))
    return web.json_response(data, status=200)


# Mock endpoints
@qa_routes.get('/qa/db/mock')
async def handle_qa_database_mocking(
    request: web.Request,
) -> web.StreamResponse:
    """
    Endpoint for running mock scripts
    """

    ref_space_booking = 'my.vars.factor_space_booking'
    ref_venue_booking = 'my.vars.factor_venue_booking'
    file_loc = './backend/db/scripts/db/sql/psql_data_generator.sql'

    with contextlib.suppress(Exception):
        factor = request.rel_url.query['factor_space_booking']

        if float(factor):
            c = (
                f'sed -i "s/.*SET session {ref_space_booking}.*/SET session {ref_space_booking} = \'{factor}\'; '
                f'/" {file_loc}'
            )
            subprocess.call([c], shell=True)  # nosec
    with contextlib.suppress(Exception):
        factor = request.rel_url.query['factor_venue_booking']

        if float(factor):
            c = (
                f'sed -i "s/.*SET session {ref_venue_booking}.*/SET session {ref_venue_booking} = \'{factor}\'; '
                f'/" {file_loc}'
            )
            subprocess.call([c], shell=True)  # nosec

    return await stream_shell_response(commands['db_mock'], request)


class MockServiceType(enum.Enum):
    """
    Types of the service to be mocked
    """

    CHAT = 'chat'
    CRONOFY = 'cronofy'
    DEEPL = 'deepl'
    GOOGLE = 'google'
    IMAGES = 'images'
    KVK = 'kvk'


@qa_routes.get('/qa/mock')
async def handle_qa_mock(
    request: web.Request,
) -> web.Response:
    """
    Endpoint for enabling or disabling mocks for external API calls.
    """

    service_name = request.rel_url.query['service']
    allowed_service_names = [service.value for service in MockServiceType]
    if service_name not in allowed_service_names:
        return web.json_response(
            f'Allowed service names are: {", ".join(allowed_service_names)}',
            status=400,
        )

    enable = request.rel_url.query['enable']
    is_enabled = bool(strtobool(enable))  # cast query string to bool
    response__string = 'mocked' if is_enabled else 'enabled'
    response = f'{service_name.title()} API calls are {response__string}'

    if service_name == MockServiceType.GOOGLE.value:
        settings.MOCK_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE = is_enabled
        settings.MOCK_GOOGLE_MAPS_CLIENT_FIND_PLACE_RESPONSE = is_enabled
        settings.MOCK_GOOGLE_MAPS_CLIENT_AUTOCOMPLETE_RESPONSE = is_enabled
    elif service_name == MockServiceType.KVK.value:
        settings.MOCK_KVK_SUGGEST = is_enabled
    elif service_name == MockServiceType.CHAT.value:
        settings.CHAT_DISABLED = is_enabled
    elif service_name == MockServiceType.CRONOFY.value:
        settings.CRONOFY_DISABLED = is_enabled
    elif service_name == MockServiceType.IMAGES.value:
        settings.MOCK_IMAGEKIT = is_enabled
    elif service_name == MockServiceType.DEEPL.value:
        settings.DEEPL_DISABLED = is_enabled

    return web.json_response(response, status=200)


vendor_query = """
    select  *
    from    (
                select  a.account_id
                ,       a.email
                ,       count(distinct v.venue_id) as count_venues
                ,       count(distinct s.space_id) as count_spaces
                from    organisation o
                left join venue v on o.organisation_id=v.organisation_id
                left join space s on s.venue_id=v.venue_id
                left join account_organisation_role aor on aor.organisation_id=o.organisation_id
                left join account a on a.account_id=aor.account_id
                where   o.organisation_type = 'PUBLIC'::organisationtypes
                group by a.account_id, a.email
            ) as ab
    where   count_venues = :venue_count and count_spaces = :space_count;
    """

get_account_query = """
    select  account_id, email
    from    account
    where   email = :email or account_id = :account_id;
    """


@qa_routes.get('/qa/query/get_vendor')
async def handle_qa_query_get_vendor(request: web.Request) -> web.Response:
    venue_count = request.rel_url.query['venue_count']
    space_count = request.rel_url.query['space_count']

    async with request.app['pool'].acquire() as connection:
        raw_record = await connection.fetchrow_b(
            vendor_query,
            venue_count=int(venue_count),
            space_count=int(space_count),
        )

    return web.json_response(dict(raw_record), status=200)


@qa_routes.get('/qa/query/make_prospect_space')
async def handle_qa_query_make_prospect_space(
    request: web.Request,
) -> web.Response:
    space_id = request.rel_url.query.get('space_id')

    if not space_id:
        raise web.HTTPBadRequest(
            reason='Space ID must be provided',
        )

    space_id = int(space_id)
    error_text = (
        f'Failed to make the space with ID {space_id} a prospect space'
    )

    async with request.app['pool'].acquire() as connection:
        # set the space organisation service fee to 0
        service_fee = await connection.fetchval_b(
            """
            update  organisation o
            set     service_fee = 0
            from    "space" s
            join    venue v on v.venue_id = s.venue_id
            join    organisation o2 on o2.organisation_id = v.organisation_id
            where   s.space_id = :space_id
            and     o.organisation_id = o2.organisation_id
            returning o.service_fee;
            """,
            space_id=space_id,
        )
        if service_fee is None or service_fee > 0:
            raise web.HTTPConflict(reason=error_text)

        # adjust space booking rules
        space = await connection.fetchrow_b(
            """
            update  "space" s
            set     host_approval_th = 48
            ,       space_booking_type = 'MANUAL'::spacebookingtypes
            ,       is_prospect = true
            where   s.space_id = :space_id
            returning s.*;
            """,
            space_id=space_id,
        )

        if (
            not space.get('is_prospect')
            or space.get('space_booking_type') != 'MANUAL'
            or space.get('host_approval_th') != 48
        ):
            raise web.HTTPConflict(reason=error_text)

        # create action cards for the vendor
        await connection.execute_b(
            """
            with _selected_details as (
                select  a.account_id, o.organisation_id, v.venue_id
                from    account a
                join    account_organisation_role aor on aor.account_id = a.account_id
                join    organisation o on o.organisation_id = aor.organisation_id
                join    venue v on v.organisation_id = o.organisation_id
                join    "space" s on s.venue_id = v.venue_id
                where   s.space_id = :space_id
                limit   1
            )
            insert into event_notification(
                account_id, venue_id, space_id, organisation_id, event_type, event_status, event_name
            )
            values (
                (select account_id from _selected_details)
            ,   (select venue_id from _selected_details)
            ,   null
            ,   (select organisation_id from _selected_details)
            ,   'ACTION'::eventtypes
            ,   'ACTIVE'::eventstatuses
            ,   'update_profile'::eventnames
            ),
            (
                (select account_id from _selected_details)
            ,   (select venue_id from _selected_details)
            ,   null
            ,   (select organisation_id from _selected_details)
            ,   'ACTION'::eventtypes
            ,   'ACTIVE'::eventstatuses
            ,   'update_organisation_details'::eventnames
            ),
            (
                (select account_id from _selected_details)
            ,   (select venue_id from _selected_details)
            ,   null
            ,   (select organisation_id from _selected_details)
            ,   'ACTION'::eventtypes
            ,   'ACTIVE'::eventstatuses
            ,   'update_location_details'::eventnames
            ),
            (
                (select account_id from _selected_details)
            ,   (select venue_id from _selected_details)
            ,   :space_id
            ,   (select organisation_id from _selected_details)
            ,   'ACTION'::eventtypes
            ,   'ACTIVE'::eventstatuses
            ,   'update_space_details'::eventnames
            )
            """,
            space_id=space_id,
        )

    return web.json_response({'space_id': space_id}, status=200)


@qa_routes.get('/qa/query/create_coupon')
async def handle_qa_query_create_coupon(request: web.Request) -> web.Response:
    space_id = request.rel_url.query.get('space_id')
    venue_id = request.rel_url.query.get('venue_id')
    code = request.rel_url.query.get('code')
    discount = request.rel_url.query.get('discount')
    is_multi_use = request.rel_url.query.get('is_multi_use', 'false')
    usage_limit = request.rel_url.query.get('usage_limit', '999')

    if not any([space_id, venue_id]):
        raise web.HTTPBadRequest(
            reason='Space or venue ID must be provided',
        )

    if not all([code, discount]):
        raise web.HTTPBadRequest(
            reason='Code and discount rate must be provided',
        )

    if space_id:
        space_id = int(space_id)

    if venue_id:
        venue_id = int(venue_id)

    async with request.app['pool'].acquire() as connection:
        query = """
            insert into coupon(
                venue_id, space_id, coupon_code, starts_from,
                discount_percentage, is_multi_use, is_active, usage_limit
            )
            select  :venue_id
            ,       :space_id
            ,       :code
            ,       now()
            ,       :discount
            ,       :is_multi_use
            ,       true
            ,       :usage_limit
            returning coupon_id;
            """

        coupon_id = await connection.fetchval_b(
            query,
            space_id=funcs.cast(space_id, 'int'),
            venue_id=funcs.cast(venue_id, 'int'),
            code=funcs.cast(code, 'varchar'),
            discount=funcs.cast(int(discount), 'int'),
            is_multi_use=funcs.cast(is_multi_use == 'true', 'boolean'),
            usage_limit=funcs.cast(int(usage_limit), 'int'),
        )

    return web.json_response({'coupon_id': coupon_id}, status=200)


# Trigger endpoints
@qa_routes.get('/qa/trigger/booking')
async def handle_qa_booking_status_trigger(
    request: web.Request,
) -> web.Response:
    """
    Endpoint for triggering the booking notifications by setting the booking status
    """

    booking_id = request.rel_url.query['booking_id']
    booking_status = request.rel_url.query['status']
    query = ''
    response = f'Status {booking_status} can not be applied to the booking with ID {booking_id}'
    invoice_payload = {}

    async with request.app['pool'].acquire() as connection:
        booking = await connection.fetchrow(
            """
            select b.* from booking b where b.booking_id = $1;
            """,
            int(booking_id),
        )
        if not booking:
            raise web.HTTPNotFound(
                reason=f'Booking with ID {booking_id} does not exist',
            )

        if booking_status == 'expired':
            query = """
            update      booking b
            set         ts_reservation_end = now() - interval '1 hour'
            where       b.booking_id = :booking_id
            and         b.booking_status not in ('PAID','DRAFT','CANCELLED','EXPIRED')
            returning   b.*;
        """

        elif booking_status == 'passed':
            query = """
            with updated_order as (
                update  "order" o
                set     total_paid = case when (:is_afterpay_requested is true) then 0.0 else o.total_paid end
                where   o.booking_id = :booking_id
            )
            update      booking b
            set         booking_start = now() - interval '2 days 1 hour'
            ,           booking_end = now() - interval '2 days'
            where       b.booking_id = :booking_id
            and         (
                            b.booking_status = 'PAID'::bookingstatuses
                            or (
                                b.booking_status = 'PENDING'::bookingstatuses
                                and b.is_afterpay_requested is true
                            )
                        )
            returning   b.*;
        """

        elif booking_status == 'paid':
            guest_user = await connection.fetchrow(
                """
                select  a.*
                from    account a
                join    rel_booking_account rba on a.account_id = rba.account_id
                join    booking b on rba.booking_id = b.booking_id
                where   b.booking_id = $1;
                """,
                int(booking_id),
            )

            vendor_user = await connection.fetchrow(
                """
                select  a.*
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    booking b on o.organisation_id = b.organisation_id
                where   b.booking_id = $1;
                """,
                int(booking_id),
            )

            host_recipients = await connection.fetchrow(
                """
                select 	array_agg(
                            jsonb_build_object(
                                'account_id', a.account_id,
                                'company_name', org.organisation_name,
                                'address', g.address,
                                'company_coc_number', org.coc,
                                'company_vat_number', org.vat_number,
                                'email', a.email,
                                'phone', a.phone,
                                'locale', a.locale,
                                'full_name', trim(concat(a.first_name, ' ', a.last_name)),
                                'role', r.role_type
                            )
                        )
                from	booking b
                join	organisation org on org.organisation_id = b.organisation_id
                join	account_organisation_role aor on aor.organisation_id = org.organisation_id
                join	"role" r on r.role_id = aor.role_id
                join	account a on aor.account_id = a.account_id
                join	geo g on g.geo_id = org.finance_geo_id
                join	"order" o on b.booking_id = o.order_id
                where 	o.order_id = $1
                and     r.role_type = 'OWNER'::roletype
                """,
                int(booking_id),
            )

            # if settings.ENVIRONMENT == 'test':
            invoice_payload = {
                'name': 'ASQ Test',
                'order': {
                    'booking': {
                        'booking_id': booking_id,
                        'space_name': 'Custom internal name only visible for vendor',
                        'venue_name': 'Huge palace with stuuning view at sightseeing location',
                        'booking_end': '23:30',
                        'booking_date': '23-12-2022',
                        'booking_start': '22:00',
                        'payment_invoice_id': '2022-12/2',
                    },
                    'order_id': booking_id,
                    'recipient': {
                        'role': 'vendor'
                        if booking['is_afterpay_requested']
                        else 'booker',
                        'email': 'test@asq.global',
                        'phone': '+380500000000',
                        'locale': 'NL',
                        'address': None,
                        'full_name': 'test User',
                        'account_id': 1,
                        'company_name': 'The Gradient',
                        'company_coc_number': '71620850',
                        'company_vat_number': 'NL123456789B01',
                    },
                    'vendor': host_recipients[0],
                    'vat_total': 3.6225,
                    'booking_id': booking_id,
                    'order_meta': {
                        'email': None,
                        'phone': None,
                        'comment': None,
                        'full_name': None,
                        'kvk_number': None,
                        'billing_address': None,
                        'organisation_name': None,
                        'afterpay_description': None,
                    },
                    'total_paid': 20.87,
                    'ts_created': '21 Dec 2022, 14:57',
                    'order_state': 'PAID',
                    'order_total': 20.87,
                    'service_fee': 2.25,
                    'order_status': 'PAID',
                    'payment_link': 'https://www.mollie.com/payscreen/select-method/uwUwPbN7se',
                    'discount_total': 0.0,
                    'order_subtotal': 15.0,
                    'refunded_total': 0.0,
                    'service_fee_vat': 0.47,
                    'order_dispute_th': 24,
                    'service_fee_total': 2.72,
                    'ts_host_approval_dl': None,
                    'ts_order_dispute_dl': None,
                    'order_total_vat_excl': 17.25,
                    'ts_offer_validity_dl': None,
                    'is_afterpay_requested': False,
                    'ts_customer_approval_dl': None,
                    'ts_order_cancellation_dl': 1622210400,
                    'ts_payment_expiration_dl': 1622101129,
                },
                'emails': [vendor_user['email']]
                if booking['is_afterpay_requested']
                else [guest_user['email']],
                'locale': vendor_user['locale']
                if booking['is_afterpay_requested']
                else guest_user['locale'],
                'invoice': {
                    "order_id": 1,
                    'invoice_id': '2022-12/2',
                    'ts_created': '21/12/2022',
                    'invoice_type': 'PROOF_OF_PAYMENT',
                    'invoice_year': 2022,
                    'invoice_month': 12,
                    'payout_status': None,
                    'invoice_number': 1,
                },
                'order_items': [
                    {
                        'vat': 3.47,
                        'discount': 0.0,
                        'order_id': 1,
                        'quantity': 1,
                        'vat_rate': 21,
                        'booking_id': 1,
                        'max_guests': None,
                        'payment_id': 'tr_eo9UAeW5CN',
                        'space_name': 'Custom internal name only visible for vendor',
                        'service_fee': 1.5,
                        'reference_id': 1,
                        'service_name': None,
                        'service_type': None,
                        'discount_rate': 0,
                        'order_item_id': 3,
                        'replacement_id': None,
                        'order_item_name': None,
                        'order_item_type': 'SPACE',
                        'discount_applied': False,
                        'order_item_price': 15.0,
                        'order_item_total': 19.97,
                        'service_fee_rate': settings.DEFAULT_SERVICE_FEE_RATE,
                        'order_item_status': 'PAID',
                        'configuration_name': None,
                        'order_item_description': None,
                        'order_item_total_vat_excl': 15.0,
                    },
                    {
                        'vat': 0.0,
                        'discount': 0.0,
                        'order_id': 1,
                        'quantity': 1,
                        'vat_rate': 21,
                        'booking_id': 1,
                        'max_guests': 23,
                        'payment_id': 'tr_eo9UAeW5CN',
                        'space_name': 'Custom internal name only visible for vendor',
                        'service_fee': 0.0,
                        'reference_id': 1,
                        'service_name': None,
                        'service_type': None,
                        'discount_rate': 0,
                        'order_item_id': 4,
                        'replacement_id': None,
                        'order_item_name': None,
                        'order_item_type': 'CONFIGURATION',
                        'discount_applied': False,
                        'order_item_price': 0.0,
                        'order_item_total': 0.0,
                        'service_fee_rate': settings.DEFAULT_SERVICE_FEE_RATE,
                        'order_item_status': 'PAID',
                        'configuration_name': 'BLOCK',
                        'order_item_description': None,
                        'order_item_total_vat_excl': 0.0,
                    },
                ],
                'vat_breakdown': {
                    'vat_9': {
                        'vat_rate': 9,
                        'vat_total': 0.0,
                        'items_total': 0.0,
                    },
                    'vat_21': {
                        'vat_rate': 21,
                        'vat_total': 3.46,
                        'items_total': 16.5,
                    },
                },
            }

            query = """
                with updated_order_items as (
                    update  order_item oi
                    set     order_item_status = 'PAID'::orderitemstatuses
                    ,       payment_id = 'tr_WDqYK6vllg'
                    ,       ts_updated = now()
                    where   oi.booking_id = :booking_id
                ),
                updated_order as (
                    update      "order" o
                    set         order_status = case when(:is_afterpay_requested is true)
                                then 'PASSED'::orderstatuses else 'PAID'::orderstatuses end
                    ,           order_state = 'PAID'::orderstates
                    ,           total_paid = order_total
                    ,           ts_payment_expiration_dl = case when (:is_afterpay_requested is true)
                                then now() + interval '2 weeks' else o.ts_payment_expiration_dl end
                    ,           ts_updated = now()
                    where       o.booking_id = :booking_id
                ),
                updated_booking as (
                    update  booking b
                    set     booking_status = case when(:is_afterpay_requested is true)
                            then 'PASSED'::bookingstatuses else 'PAID'::bookingstatuses end
                    ,       ts_updated = now()
                    where   b.booking_id = :booking_id
                    returning *
                ),
                inserted_proof_of_payment_task as (
                    insert into task_queue(event_name, payload)
                    select  'proof_of_payment',
                            :payload
                    limit   1
                )
                select * from updated_booking;
            """

        elif booking_status == 'failed':
            query = """
                with updated_order as (
                    update      "order" o
                    set         order_state = 'PAYMENT_FAILED'::orderstates
                    where       o.booking_id = :booking_id
                )
                select * from booking where booking_id = :booking_id;
            """

        if query:
            record = await connection.fetchrow_b(
                query,
                booking_id=funcs.cast(int(booking_id), 'int'),
                payload=funcs.cast(invoice_payload, 'json'),
                is_afterpay_requested=funcs.cast(
                    booking.get('is_afterpay_requested', False), 'bool'
                ),
            )

            if record is not None:
                booking = BookingModel(**record)
                response = booking.model_dump()

            if booking_status != 'paid':
                await connection.execute(
                    'select * from booking_check_for_reservation_dl();'
                )
                await connection.execute(
                    'select * from booking_check_event_passed();'
                )

    return web.json_response(response, status=200)


@qa_routes.get('/qa/trigger/payout-check')
async def handle_qa_payout_check(request: web.Request) -> web.Response:
    """
    Endpoint for triggering the cron job for payouts check
    """
    async with request.app['pool'].acquire() as connection:
        query = 'select * from check_for_payouts ();'
        await connection.execute(query)
    return web.json_response({'result': 'success'})


@qa_routes.get('/qa/trigger/payout/booking')
async def handle_qa_payout_adjustment(request: web.Request) -> web.Response:
    """
    Endpoint for triggering the booking notifications by setting the booking status
    """
    booking_id = request.rel_url.query.get('booking_id')

    if not booking_id:
        response = {'result': '`booking_id` is a mandatory query parameter'}
        return web.json_response(response, status=400)

    async with request.app['pool'].acquire() as connection:
        query = """
            with updated_booking as (
                update  booking b
                set     booking_status = 'PASSED'::bookingstatuses
                ,       is_on_dispute = false
                ,       ts_updated = now()
                where   b.booking_id = :booking_id
                returning b.*
            )
            , updated_order as (
                update  "order" o
                set     order_status = 'PAID'::orderstatuses
                ,       ts_order_dispute_dl = now() - interval '1 day'
                ,       ts_updated = now()
                where   o.booking_id = :booking_id
                returning o.*
            )
            select		b.booking_status
            ,           oi.payment_id
            ,           ob.iban
            ,           ob.is_active as is_iban_activated
            ,           o.order_status
            ,           b.is_on_dispute as is_booking_on_dispute
            ,           o.ts_order_dispute_dl at time zone 'utc' as order_dispute_threshold
            from		updated_order o
            join		updated_booking b on b.booking_id = o.booking_id
            join        order_item oi on o.order_id = oi.order_id
            join		organisation org on org.organisation_id = b.organisation_id
            left join   organisation_bank ob on ob.organisation_id = org.organisation_id;
            """
        payout_conditions = await connection.fetchrow_b(
            query,
            booking_id=funcs.cast(int(booking_id), 'int'),
        )

        if not payout_conditions:
            response = {'result': f'Booking with ID {booking_id} not found'}
            return web.json_response(response, status=404)

        payout_conditions_as_dict = dict(payout_conditions)
        has_payment_id = (
            payout_conditions_as_dict.get('payment_id') is not None
        )

        if has_payment_id:
            response = {
                'result': f'Trying to set booking to payout. Payout conditions: {payout_conditions_as_dict}'
            }
        else:
            response = {
                'result': (
                    f'Booking is not ready for payout. '
                    f'Please check the payment or organisation payout details. '
                    f'Payout conditions: {payout_conditions_as_dict}'
                )
            }

    return web.json_response(response, status=200)


@qa_routes.get('/qa/trigger/agenda-sync')
async def handle_qa_space_agenda_sync_trigger(
    request: web.Request,
) -> web.Response:
    """
    Endpoint for triggering the space agenda synchronization mock
    """

    space_id = request.rel_url.query['space_id']
    status_code = 200
    response = (
        f'Agenda of the space {space_id} has been synchronized (mocked).'
    )

    try:
        async with request.app['pool'].acquire() as connection:
            # first check if already synchronized
            is_synchronized = await connection.fetchval_b(
                """
                select 1 from space_calendar where space_id = :space_id::int and is_synchronized is true;
                """,
                space_id=int(space_id),
            )
            if bool(is_synchronized):
                return web.json_response(response, status=status_code)

            space_calendar_access_id = await connection.fetchval_b(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, provider_name, provider_service
                )
                select  a.account_id
                ,       s.space_id
                ,       'dummy_profile_id' || a.account_id::varchar
                ,       'dummy_access_token'
                ,       'dummy_refresh_token'
                ,       'google'
                ,       'google'
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    venue v on o.organisation_id = v.organisation_id
                join    "space" s on v.venue_id = s.venue_id
                join    "role" r on aor.role_id = r.role_id
                where   s.space_id = :space_id::int
                and     r.role_type = 'OWNER'::roletype
                returning space_calendar_access_id;
                """,
                space_id=int(space_id),
            )

            await connection.execute_b(
                """
                insert into space_calendar(
                    space_id, calendar_id, space_calendar_access_id, calendar_name, is_deleted, is_synchronized, is_new
                )
                select  :space_id
                ,       'dummy_calendar_id' || :space_id::int::varchar
                ,       :access_id::int
                ,       'Mocked calendar'
                ,       false
                ,       true
                ,       true;
                """,
                space_id=int(space_id),
                access_id=space_calendar_access_id,
            )
    except Exception as exc:
        response = str(exc)
        status_code = 409

    return web.json_response(response, status=status_code)


@qa_routes.get('/qa/trigger/collection')
async def handle_qa_collection_trigger(
    request: web.Request,
) -> web.Response:
    """
    Endpoint for triggering the collection mock for the organization with given venue ID
    """

    venue_id = request.rel_url.query['venue_id']
    status_code = 200
    response = {
        'status': f'Collection for the venue {venue_id} has been mocked.',
        'code': 200,
        'collection_id': None,
    }

    if not venue_id:
        status_code = 400
        response['status'] = 'No venue ID provided'
        response['code'] = status_code
        return web.json_response(response, status=status_code)

    venue_id = int(venue_id)

    try:
        async with request.app['pool'].acquire() as connection:
            # get organization ID
            organization_id = await connection.fetchval_b(
                """
                select organisation_id from venue where venue_id = :venue_id::int;
                """,
                venue_id=venue_id,
            )
            if not organization_id:
                status_code = 404
                response['status'] = 'Venue organization not found'
                response['code'] = status_code
                return web.json_response(response, status=status_code)

            # create collection and relations with organization
            collection_id = await connection.fetchval_b(
                """
                with inserted_collection as (
                    insert into collection(collection_name, has_public_page)
                    select  o.organisation_name
                    ,       true
                    from    organisation o
                    where   o.organisation_id = :organization_id::int
                    returning collection_id
                )
                insert into rel_organisation_collection(organisation_id, collection_id)
                select  :organization_id::int
                ,       c.collection_id
                from    inserted_collection c
                returning collection_id;
                """,
                organization_id=organization_id,
            )
            if not collection_id:
                status_code = 404
                response['status'] = 'Failed to create collection'
                response['code'] = status_code
                return web.json_response(response, status=status_code)

            image_url = (
                'https://media.asq.global/examples/venue/1_3STb78KM0.jpg'
            )

            # add collection logo
            await connection.execute_b(
                """
                insert into image(entity_id, entity_type, "order", image_url)
                select  :collection_id::int
                ,       'ORGANISATION'::imageentitytypes
                ,       0
                ,       :image_url::varchar;
                """,
                collection_id=collection_id,
                image_url=image_url,
            )
    except Exception as exc:
        response['status'] = str(exc)
        response['code'] = 409
    else:
        response['collection_id'] = collection_id

    return web.json_response(response, status=status_code)


# Account endpoints
@qa_routes.get('/qa/account/login')
async def handle_qa_login(request: web.Request) -> web.Response:
    account, account_id, email = (None,) * 3

    try:
        account_id = request.rel_url.query.get('account_id')
        if account_id and account_id.isdigit():
            account_id = int(account_id)
    except Exception:  # nosec
        pass  # nosec
    else:
        if not account_id:
            email = request.rel_url.query.get('email')

        async with request.app['pool'].acquire() as connection:
            raw_record = await connection.fetchrow_b(
                get_account_query, account_id=account_id, email=email
            )
            account = dict(raw_record)

    cache = request.app['redis']
    data = await AccountMixin()._account_with_tokens(cache, account)

    return web.json_response(data, status=200)


@qa_routes.get('/qa/account/permissions')
async def handle_qa_user_permissions(request: web.Request) -> web.Response:
    account_id = request.rel_url.query.get('account_id')
    allowed_cancellation = request.rel_url.query.get('allowedCancellation')
    status = 404
    response = 'Account ID is not provided'

    if not account_id:
        return web.json_response(response, status=status)
    account_id = int(account_id)
    allowed_cancellation = allowed_cancellation == 'true'

    try:
        async with request.app['pool'].acquire() as connection:
            response = await connection.fetchrow_b(
                """
                update  account a
                set     event_permissions = jsonb_build_object(
                            'ALLOWED_TO_ACTIVATE_SPACES_WITHOUT_SYNC', (
                                a.event_permissions->'ALLOWED_TO_ACTIVATE_SPACES_WITHOUT_SYNC'
                            ),
                            'ALLOWED_TO_SET_SPACE_BOOKING_TYPES', (
                                a.event_permissions->'ALLOWED_TO_SET_SPACE_BOOKING_TYPES'
                            ),
                            'ALLOWED_TO_CANCEL_PAID_BOOKINGS_AS_VENDOR', :allowed_cancellation::boolean
                        )
                where   a.account_id = :account_id::int
                returning   a.account_id, a.event_permissions;
                """,
                account_id=account_id,
                allowed_cancellation=allowed_cancellation,
            )
            response = dict(response)
    except Exception as exc:
        response = str(exc)
        status = 409
    else:
        status = 200

    return web.json_response(response, status=status)


@qa_routes.get('/qa/account/login/admin')
async def handle_qa_login_as_admin(request: web.Request) -> web.Response:
    async with request.app['pool'].acquire() as connection:
        account = await connection.fetchrow_b(
            """
            select  a.account_id, a.email
            from    account a
            where   a.is_admin = true
            limit   1;
            """
        )

    cache = request.app['redis']
    data = await AccountMixin()._account_with_tokens(cache, dict(account))
    return web.json_response(data, status=200)


@qa_routes.get('/qa/account/validation_token')
async def handle_qa_validation_token(request: web.Request) -> web.Response:
    response = {
        'error': 'Check the logs by running: `docker logs backend --tail 100`'
    }
    cache = request.app['redis']

    with contextlib.suppress(Exception):
        email = request.rel_url.query.get('email')

        if email:
            email_verification_request = (
                await cache.get(f'verification_request:email:{email}')
            ) or json.dumps({}).encode('utf-8')
            email_request_for_auth_token = (
                await cache.get(f'request_for_auth_token:{email}')
            ) or json.dumps({}).encode('utf-8')

            email_verification_request_link = None
            email_verification_request_decoded = json.loads(
                email_verification_request
            )
            if email_verification_request_decoded:
                token = email_verification_request_decoded['token']
                old_email = email_verification_request_decoded['account'][
                    'email'
                ]
                token = base64.b64encode(
                    f'{token}:{old_email}:{email}'.encode()
                ).decode()
                token = token.replace('=', '')
                email_verification_request_link = (
                    f'{settings.SITE_URL}?verify-email={token}'
                )

            email_request_for_auth_token_link = None
            email_request_for_auth_token_decoded = json.loads(
                email_request_for_auth_token
            )
            if email_request_for_auth_token_decoded:
                token = email_request_for_auth_token_decoded['token']
                email_request_for_auth_token_link = (
                    f'{settings.SITE_URL}?token={token}'
                )

            response = {
                'email_request_for_auth_token': email_verification_request_link,
                'email_verification_request': email_request_for_auth_token_link,
                **email_verification_request_decoded,
            }

    with contextlib.suppress(Exception):
        phone = request.rel_url.query.get('phone')

        if phone:
            phone_verification_request = (
                await cache.get(f'verification_request:phone:+{phone}')
            ) or json.dumps({}).encode('utf-8')
            phone_request_for_auth_token = (
                await cache.get(f'request_for_auth_token:+{phone}')
            ) or json.dumps({}).encode('utf-8')

            phone_verification_request_code = None
            phone_verification_request_decoded = json.loads(
                phone_verification_request
            )
            if phone_verification_request_decoded:
                phone_verification_request_code = (
                    phone_verification_request_decoded.get('code')
                )

            phone_request_for_auth_token_code = None
            phone_request_for_auth_token_decoded = json.loads(
                phone_request_for_auth_token
            )
            if phone_request_for_auth_token_decoded:
                phone_request_for_auth_token_code = (
                    phone_request_for_auth_token_decoded.get('code')
                )

            response = {
                'phone_request_for_auth_token': phone_request_for_auth_token_code,
                'phone_verification_request': phone_verification_request_code,
            }

    return web.json_response(response, status=200)


# Redis endpoints
@qa_routes.get('/qa/redis/flush_all')
async def handle_qa_redis_flush_all(request: web.Request) -> web.Response:
    redis = request.app['redis']
    with contextlib.suppress(Exception):
        is_flushed = await redis.flushall()

        await warm_up_cache(request.app)

        response = {'success': is_flushed}
    return web.json_response(response, status=200)
