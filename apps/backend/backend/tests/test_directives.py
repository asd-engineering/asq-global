"""
backend.tests.test_directives
"""

import pytest
from buildpg import V
from mock import Mock

from backend.apps.account.models import AccountModel
from backend.apps.role.role_type import RoleType
from backend.tests.conftest import not_raises
from backend.utils.directives.auth import (
    AuthPermissionDirective,
    ShowIfAuthDirective,
    AdminPermissionDirective,
    VendorPermissionDirective,
)
from backend.utils.directives.role import OwnerPermissionDirective
from backend.utils.exceptions import ApiPermissionError, ApiAccessError


async def coroutine(*args, **kwargs):
    return args


async def get_vendor_by_id(conn, account_id):
    """
    Get vendor by id
    """

    account = await conn.fetchrow(
        """
        update  account a
        set     account_state = 'VENDOR'::accountstates
        from    account a1
        join    account_organisation_role aor on a1.account_id = aor.account_id
        join    organisation o on aor.organisation_id = o.organisation_id
        where   a.account_id = $1 and a.account_id = a1.account_id
        returning a1.*, o.organisation_id;
        """,
        account_id,
    )
    assert account
    return AccountModel(**account)


async def make_team_member(conn, account_id):
    """
    Make team member
    """

    await conn.execute(
        """
        update account_organisation_role aor
        set role_id = (select role_id from "role" where role_type = 'VENUE_MANAGER'::roletype)
        where aor.account_id = $1;
        """,
        account_id,
    )


async def get_different_account(conn, account_id, account_state='VENDOR'):
    """
    Get different account
    """

    if account_state == 'VENDOR':
        account = await conn.fetchrow(
            """
            select  a.*, o.organisation_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            where   a.account_id != $1 and account_state = 'VENDOR'::accountstates;
            """,
            account_id,
        )
        assert account
    else:
        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            where   a.account_id != $1 and account_state = 'BOOKER'::accountstates;
            """,
            account_id,
        )
        assert account
    return AccountModel(**account)


async def change_account_state(conn, account_id, account_state):
    """
    Change account state
    """

    account = await conn.fetchrow(
        """
        update  account a
        set     account_state = $2::accountstates
        where   a.account_id = $1
        returning *;
        """,
        account_id,
        account_state,
    )
    assert account
    return AccountModel(**account)


async def get_space_owner(conn, user_type):
    """
    Get space owner
    """

    space = await conn.fetchrow(
        """
        select  s.space_id, a.account_id
        from    "space" s
        join    venue v on s.venue_id = v.venue_id
        join    organisation o on v.organisation_id = o.organisation_id
        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
        join    account a on aor.account_id = a.account_id
        order by random()
        limit   1;
        """
    )
    assert space
    space_id = space['space_id']

    account = await get_vendor_by_id(conn, space['account_id'])
    if user_type == 'team_member':
        await make_team_member(conn, space['account_id'])

    return account, space_id


async def get_spaces_owner(conn):
    """
    Get spaces owner
    """

    spaces = await conn.fetchrow(
        """
        select  array_agg(s.space_id) as space_ids, a.account_id
        from    venue v
        join    "space" s on v.venue_id = s.venue_id
        join    organisation o on v.organisation_id = o.organisation_id
        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
        join    account a on aor.account_id = a.account_id
        group by a.account_id
        having  count(s.space_id) > 2
        limit   1;
        """
    )
    assert spaces
    space_ids = spaces['space_ids']

    account = await get_vendor_by_id(conn, spaces['account_id'])
    return account, space_ids


async def get_venue_owner(conn, user_type):
    """
    Get venue owner
    """

    venue = await conn.fetchrow(
        """
        select  v.venue_id, a.account_id
        from    venue v
        join    organisation o on v.organisation_id = o.organisation_id
        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
        join    account a on aor.account_id = a.account_id
        order by random()
        limit   1;
        """
    )
    assert venue
    venue_id = venue['venue_id']

    account = await get_vendor_by_id(conn, venue['account_id'])
    if user_type == 'team_member':
        await make_team_member(conn, venue['account_id'])
    return account, venue_id


async def get_organisation_owner(conn, user_type):
    """
    Get organisation owner
    """

    organisation = await conn.fetchrow(
        """
        select  o.organisation_id, a.account_id
        from    organisation o
        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
        join    account a on aor.account_id = a.account_id
        order by random()
        limit   1;
        """
    )
    assert organisation
    organisation_id = organisation['organisation_id']

    account = await get_vendor_by_id(conn, organisation['account_id'])
    if user_type == 'team_member':
        await make_team_member(conn, organisation['account_id'])
    return account, organisation_id


async def get_collection_owner(conn, user_type):
    """
    Get collection owner
    """

    collection = await conn.fetchrow(
        """
        select  c.collection_id, a.account_id
        from    collection c
        join    rel_organisation_collection roc on c.collection_id = roc.collection_id
        join    organisation o on roc.organisation_id = o.organisation_id
        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
        join    account a on aor.account_id = a.account_id
        order by random()
        limit   1;
        """
    )
    assert collection
    collection_id = collection['collection_id']

    account = await get_vendor_by_id(conn, collection['account_id'])
    if user_type == 'team_member':
        await make_team_member(conn, collection['account_id'])
    return account, collection_id


async def get_booking_owner(conn, user_type):
    """
    Get booking owner
    """

    if user_type in ('vendor', 'team_member'):
        booking = await conn.fetchrow(
            """
            select  b.booking_id, a.account_id
            from    booking b
            join    "space" s on b.space_id = s.space_id
            join    organisation o on b.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            order by random()
            limit   1;
            """
        )
        assert booking
        booking_id = booking['booking_id']

        account = await get_vendor_by_id(conn, booking['account_id'])
        if user_type == 'team_member':
            await make_team_member(conn, booking['account_id'])
    else:
        booking = await conn.fetchrow(
            """
            select  b.booking_id, a.account_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    account a on a.account_id = rba.account_id
            order by random()
            limit   1;
            """
        )
        assert booking
        booking_id = booking['booking_id']

        if user_type == 'payer':
            # create payer
            account = await conn.fetchrow(
                """
                with inserted_payer as (
                    insert into rel_booking_account(account_id, booking_id, relation_type, organisation)
                    values (
                        (
                            select  a.account_id
                            from    account a
                            left join account_organisation_role aor on a.account_id = aor.account_id
                            where   aor.account_id is null
                            and     a.account_state = 'BOOKER'::accountstates
                            limit   1
                        ),
                        $1,
                        'payer',
                        null
                    )
                    returning account_id
                )
                select  a.*
                from    account a
                where   a.account_id = (select account_id from inserted_payer);
                """,
                booking_id,
            )
            assert account
            account = AccountModel(**account)
        else:
            account = await change_account_state(
                conn,
                booking['account_id'],
                'VENDOR' if user_type == 'booker_as_vendor' else 'BOOKER',
            )
    return account, booking_id


async def get_invoice_owner(conn, user_type):
    """
    Get invoice owner
    """

    if user_type in ('booker', 'payer'):
        invoice = await conn.fetchrow(
            """
            select  i.invoice_id, a.account_id
            from    invoice i
            join    "order" o on i.order_id = o.order_id
            join    booking b on o.booking_id = b.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    account a on rba.account_id = a.account_id
            where   rba.relation_type = $1::bookingaccountrelationtypes
            order by random()
            limit   1;
            """,
            user_type,
        )
        assert invoice
        invoice_id = invoice['invoice_id']
        account = await change_account_state(
            conn, invoice['account_id'], 'BOOKER'
        )
    else:
        invoice = await conn.fetchrow(
            """
            insert into invoice(invoice_type, order_id)
            select  'PAYOUT'::invoicetypes
            ,       o.order_id
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            join    "role" r on aor.role_id = r.role_id
            where   r.role_type = 'OWNER'::roletype
            order by random()
            limit   1
            returning *;
            """
        )
        assert invoice
        invoice_id = invoice['invoice_id']

        # get account
        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation org on aor.organisation_id = org.organisation_id
            join    booking b on org.organisation_id = b.organisation_id
            join    "order" o on b.booking_id = o.booking_id
            join    "role" r on aor.role_id = r.role_id
            join    invoice i on o.order_id = i.order_id
            where   r.role_type = 'OWNER'::roletype
            and     i.invoice_id = $1;
            """,
            invoice_id,
        )
        assert account
        account = AccountModel(**account)
    return account, invoice_id


async def get_not_organisation_owner(conn):
    """
    Get not organisation owner
    """

    organisation = await conn.fetchrow(
        """
        select  o.organisation_id, a.account_id
        from    organisation o
        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
        join    account a on aor.account_id = a.account_id
        order by random()
        limit   1;
        """
    )
    assert organisation
    organisation_id = organisation['organisation_id']
    account = await get_different_account(conn, organisation['account_id'])
    return account, organisation_id


async def get_not_space_owner(conn):
    """
    Get not space owner
    """

    space = await conn.fetchrow(
        """
        select  s.space_id, a.account_id
        from    "space" s
        join    venue v on s.venue_id = v.venue_id
        join    organisation o on v.organisation_id = o.organisation_id
        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
        join    account a on aor.account_id = a.account_id
        order by random()
        limit   1;
        """
    )
    assert space
    space_id = space['space_id']
    account = await get_different_account(conn, space['account_id'])
    return account, space_id


async def get_not_venue_owner(conn):
    """
    Get not venue owner
    """

    venue = await conn.fetchrow(
        """
        select  v.venue_id, a.account_id
        from    venue v
        join    organisation o on v.organisation_id = o.organisation_id
        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
        join    account a on aor.account_id = a.account_id
        order by random()
        limit   1;
        """
    )
    assert venue
    venue_id = venue['venue_id']
    account = await get_different_account(conn, venue['account_id'])
    return account, venue_id


async def get_not_collection_owner(conn):
    """
    Get not collection owner
    """

    collection = await conn.fetchrow(
        """
        select  c.collection_id, a.account_id
        from    collection c
        join    rel_organisation_collection roc on c.collection_id = roc.collection_id
        join    organisation o on roc.organisation_id = o.organisation_id
        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
        join    account a on aor.account_id = a.account_id
        order by random()
        limit   1;
        """
    )
    assert collection
    collection_id = collection['collection_id']
    account = await get_different_account(
        conn, collection['account_id'], 'VENDOR'
    )
    return account, collection_id


async def get_not_booking_owner(conn, user_type):
    """
    Get not booking owner
    """

    booking = await conn.fetchrow(
        """
        select  b.booking_id, vendor.account_id as vendor_id, booker.account_id as booker_id
        from    booking b
        join    rel_booking_account booker on b.booking_id = booker.booking_id
                and booker.relation_type = 'booker'::bookingaccountrelationtypes
        join    account booker_account on booker.account_id = booker_account.account_id
        join    organisation o on b.organisation_id = o.organisation_id
        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
        join    account vendor on aor.account_id = vendor.account_id
        order by random()
        limit   1;
        """
    )
    assert booking
    booking_id = booking['booking_id']
    if user_type == 'guest':
        account = await get_different_account(
            conn, booking['booker_id'], 'BOOKER'
        )
    else:
        account = await get_different_account(
            conn, booking['vendor_id'], 'VENDOR'
        )
    return account, booking_id


async def get_not_invoice_owner(conn):
    """
    Get not invoice owner
    """

    invoice = await conn.fetchrow(
        """
        select  i.invoice_id, a.account_id
        from    invoice i
        join    "order" o on i.order_id = o.order_id
        join    booking b on o.booking_id = b.booking_id
        join    rel_booking_account rba on b.booking_id = rba.booking_id
        join    account a on rba.account_id = a.account_id
        order by random()
        limit   1;
        """
    )
    assert invoice
    invoice_id = invoice['invoice_id']
    account = await get_different_account(conn, invoice['account_id'])
    return account, invoice_id


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'expected_error,passed,logged_in',
    [
        # User is logged in
        (not_raises(ApiPermissionError), True, True),
        # Anonymous user
        (pytest.raises(ApiPermissionError), False, False),
    ],
)
async def test_auth_permission_directive(
    ttftt_engine_context,
    expected_error,
    passed,
    logged_in,
):
    with expected_error:
        directive_args = {}
        next_resolver = coroutine
        parent_node = Mock()
        args = {'passed': passed}
        info = Mock()

        if logged_in:
            async with ttftt_engine_context['app']['pool'].acquire() as conn:
                # get account
                account = await conn.fetchrow(
                    """
                    select  a.*
                    from    account a
                    limit   1;
                    """
                )

            # set up request object with account record
            req = ttftt_engine_context['req']
            req['account'] = AccountModel(**account)
            ttftt_engine_context['req'] = req

        directive = await AuthPermissionDirective().on_field_execution(
            directive_args,
            next_resolver,
            parent_node,
            args,
            ttftt_engine_context,
            info,
        )
        assert directive[1]['passed']


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'test_case,node_name,expected_error',
    [
        (
            'user_not_logged_in',
            'space_id',
            pytest.raises(ApiPermissionError),
        ),
        (
            'vendor_has_no_organisation_access',
            'organisation_id',
            pytest.raises(ApiAccessError),
        ),
        (
            'vendor_has_no_space_access',
            'space_id',
            pytest.raises(ApiAccessError),
        ),
        (
            'venor_has_no_venue_access',
            'venue_id',
            pytest.raises(ApiAccessError),
        ),
        (
            'vendor_has_no_collection_access',
            'collection_id',
            pytest.raises(ApiAccessError),
        ),
        (
            'booker_has_no_booking_access',
            'booking_id',
            pytest.raises(ApiAccessError),
        ),
        (
            'vendor_has_no_booking_access',
            'booking_id',
            pytest.raises(ApiAccessError),
        ),
        (
            'vendor_has_no_invoice_access',
            'invoice_id',
            pytest.raises(ApiAccessError),
        ),
        (
            'booker_in_vendor_state',
            'booking_id',
            pytest.raises(ApiAccessError),
        ),
        (
            'vendor_has_space_access',
            'space_id',
            not_raises(Exception),
        ),
        (
            'vendor_has_spaces_access',
            'spaces_ids',
            not_raises(Exception),
        ),
        (
            'team_member_has_space_access',
            'space_id',
            not_raises(Exception),
        ),
        (
            'vendor_has_venue_access',
            'venue_id',
            not_raises(Exception),
        ),
        (
            'team_member_has_venue_access',
            'venue_id',
            not_raises(Exception),
        ),
        (
            'vendor_has_organisation_access',
            'organisation_id',
            not_raises(Exception),
        ),
        (
            'team_member_has_organisation_access',
            'organisation_id',
            not_raises(Exception),
        ),
        (
            'vendor_has_collection_access',
            'collection_id',
            not_raises(Exception),
        ),
        (
            'vendor_has_collection_access_on_creation',
            'collection_id',
            not_raises(Exception),
        ),
        (
            'team_member_has_collection_access',
            'collection_id',
            not_raises(Exception),
        ),
        (
            'vendor_has_booking_access',
            'booking_id',
            not_raises(Exception),
        ),
        (
            'team_member_has_booking_access',
            'booking_id',
            not_raises(Exception),
        ),
        (
            'booker_has_booking_access',
            'booking_id',
            not_raises(Exception),
        ),
        (
            'payer_has_booking_access',
            'booking_id',
            not_raises(Exception),
        ),
        (
            'booker_has_invoice_access',
            'invoice_id',
            not_raises(Exception),
        ),
        (
            'payer_has_invoice_access',
            'invoice_id',
            not_raises(Exception),
        ),
        (
            'vendor_has_payout_access',
            'invoice_id',
            not_raises(Exception),
        ),
    ],
)
async def test_owner_permission_directive(  # noqa: C901
    ttftt_engine_context,  # conftest fixture
    expected_error,
    test_case,
    node_name,
):
    next_directive = coroutine
    parent_node = Mock()
    argument_node = Mock()
    argument_node.name = Mock()
    argument_node.value = Mock()
    argument_node.name.value = node_name
    argument_node.value.value = 999999

    async with ttftt_engine_context['app']['pool'].acquire() as conn:
        if test_case == 'vendor_has_space_access':
            account, space_id = await get_space_owner(conn, 'vendor')
            argument_node.value.value = space_id
        elif test_case == 'vendor_has_spaces_access':
            account, space_ids = await get_spaces_owner(conn)
            argument_node.value.value = space_ids
        elif test_case == 'team_member_has_space_access':
            account, space_id = await get_space_owner(conn, 'team_member')
            argument_node.value.value = space_id
        elif test_case == 'vendor_has_venue_access':
            account, venue_id = await get_venue_owner(conn, 'vendor')
            argument_node.value.value = venue_id
        elif test_case == 'team_member_has_venue_access':
            account, venue_id = await get_venue_owner(conn, 'team_member')
            argument_node.value.value = venue_id
        elif test_case == 'vendor_has_organisation_access':
            account, organisation_id = await get_organisation_owner(
                conn, 'vendor'
            )
            argument_node.value.value = organisation_id
        elif test_case == 'team_member_has_organisation_access':
            account, organisation_id = await get_organisation_owner(
                conn, 'team_member'
            )
            argument_node.value.value = organisation_id
        elif test_case == 'vendor_has_collection_access':
            account, collection_id = await get_collection_owner(conn, 'vendor')
            argument_node.value.value = collection_id
        elif test_case == 'vendor_has_collection_access_on_creation':
            account, _ = await get_space_owner(conn, 'vendor')
            argument_node.value.value = 0
        elif test_case == 'team_member_has_collection_access':
            account, collection_id = await get_collection_owner(
                conn, 'team_member'
            )
            argument_node.value.value = collection_id
        elif test_case == 'vendor_has_no_organisation_access':
            account, organisation_id = await get_not_organisation_owner(conn)
            argument_node.value.value = organisation_id
        elif test_case == 'vendor_has_no_space_access':
            account, space_id = await get_not_space_owner(conn)
            argument_node.value.value = space_id
        elif test_case == 'venor_has_no_venue_access':
            account, venue_id = await get_not_venue_owner(conn)
            argument_node.value.value = venue_id
        elif test_case == 'vendor_has_no_collection_access':
            account, collection_id = await get_not_collection_owner(conn)
            argument_node.value.value = collection_id
        elif test_case == 'booker_has_no_booking_access':
            account, booking_id = await get_not_booking_owner(conn, 'guest')
            argument_node.value.value = booking_id
        elif test_case == 'vendor_has_no_booking_access':
            account, booking_id = await get_not_booking_owner(conn, 'vendor')
            argument_node.value.value = booking_id
        elif test_case == 'vendor_has_no_invoice_access':
            account, invoice_id = await get_not_invoice_owner(conn)
            argument_node.value.value = invoice_id
        elif test_case == 'vendor_has_booking_access':
            account, booking_id = await get_booking_owner(conn, 'vendor')
            argument_node.value.value = booking_id
        elif test_case == 'team_member_has_booking_access':
            account, booking_id = await get_booking_owner(conn, 'team_member')
            argument_node.value.value = booking_id
        elif test_case == 'booker_has_booking_access':
            account, booking_id = await get_booking_owner(conn, 'booker')
            argument_node.value.value = booking_id
        elif test_case == 'payer_has_booking_access':
            account, booking_id = await get_booking_owner(conn, 'payer')
            argument_node.value.value = booking_id
        elif test_case == 'booker_has_invoice_access':
            account, invoice_id = await get_invoice_owner(conn, 'booker')
            argument_node.value.value = invoice_id
        elif test_case == 'payer_has_invoice_access':
            account, invoice_id = await get_invoice_owner(conn, 'payer')
            argument_node.value.value = invoice_id
        elif test_case == 'vendor_has_payout_access':
            account, invoice_id = await get_invoice_owner(conn, 'vendor')
            argument_node.value.value = invoice_id
        elif test_case == 'booker_in_vendor_state':
            account, booking_id = await get_booking_owner(
                conn, 'booker_as_vendor'
            )
            argument_node.value.value = booking_id

    if test_case != 'user_not_logged_in':
        # set up request object with account record
        req = ttftt_engine_context['req']
        req['account'] = account
        ttftt_engine_context['req'] = req

    with expected_error:
        argument_definition_node = 'InputValueDefinitionNode'
        directive = await OwnerPermissionDirective().on_argument_execution(
            {},
            next_directive,
            parent_node,
            argument_definition_node,
            argument_node,
            argument_node.value.value,
            ttftt_engine_context,
        )
        assert directive[2].name.value == node_name
        assert directive[3] == argument_node.value.value


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'expected_error,passed,is_logged_in,is_admin',
    [
        # User is logged in and admin
        (not_raises(ApiPermissionError), True, True, True),
        # User is logged in and not an admin
        (pytest.raises(ApiAccessError), False, True, False),
        # Anonymous user
        (pytest.raises(ApiPermissionError), False, False, False),
    ],
)
async def test_admin_permission_directive(
    ttftt_engine_context, expected_error, passed, is_logged_in, is_admin
):
    next_resolver = coroutine
    parent_node = Mock()
    info = Mock()

    if is_logged_in:
        where_clause = V('a.is_admin').is_(V('false'))
        if is_admin:
            where_clause = V('a.is_admin').is_(V('true'))

        async with ttftt_engine_context['app']['pool'].acquire() as conn:
            # get account
            account = await conn.fetchrow_b(
                """
                select  a.*
                from    account a
                where   :where
                limit   1;
                """,
                where=where_clause,
            )
            assert account

        # set up request object with account record
        req = ttftt_engine_context['req']
        req['account'] = AccountModel(**account)
        ttftt_engine_context['req'] = req

    with expected_error:
        directive_args = {}
        args = {'passed': passed}
        directive = await AdminPermissionDirective().on_field_execution(
            directive_args,
            next_resolver,
            parent_node,
            args,
            ttftt_engine_context,
            info,
        )
        assert directive[1]['passed']


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'test_case,expected_error,passed',
    [
        # User is vendor (organisation owner)
        ('is_vendor', not_raises(Exception), True),
        # User is a team member
        ('is_team_member', pytest.raises(ApiAccessError), False),
        # Anonymous user
        ('is_anonymous_user', pytest.raises(ApiPermissionError), False),
        # Guest user
        ('is_guest_user', pytest.raises(ApiAccessError), False),
    ],
)
async def test_vendor_permission_directive(
    ttftt_engine_context, test_case, expected_error, passed
):
    next_resolver = coroutine
    parent_node = Mock()
    info = Mock()

    account = None

    async with ttftt_engine_context['app']['pool'].acquire() as conn:
        if test_case == 'is_guest_user':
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
            account = AccountModel(**account)
        elif test_case == 'is_vendor':
            account = await conn.fetchrow(
                """
                select  a.*, r.role_type, aor.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    "role" r on aor.role_id = r.role_id
                where   r.role_type = 'OWNER'::roletype
                order by random()
                limit   1;
                """
            )
            assert account
            account = AccountModel(**account)
        elif test_case == 'is_team_member':
            account = await conn.fetchrow(
                """
                select  a.*, r.role_type, aor.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    "role" r on aor.role_id = r.role_id
                where   r.role_type = 'OWNER'::roletype
                order by random()
                limit   1;
                """
            )
            assert account
            account = AccountModel(**account)
            account.role_type = RoleType.VENUE_MANAGER

    # set up request object with account record
    req = ttftt_engine_context['req']
    req['account'] = account
    ttftt_engine_context['req'] = req

    with expected_error:
        directive_args = {}
        args = {'passed': passed}
        directive = await VendorPermissionDirective().on_field_execution(
            directive_args,
            next_resolver,
            parent_node,
            args,
            ttftt_engine_context,
            info,
        )
        assert directive[1]['passed']


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'is_resolved,logged_in',
    [
        # User is logged in
        (True, True),
        # Anonymous user
        (False, False),
    ],
)
async def test_show_if_auth_directive(
    ttftt_engine_context, is_resolved, logged_in, account_protocol
):
    directive_args = {}
    next_resolver = coroutine
    parent_node = Mock()
    args = {}
    info = Mock()

    if logged_in:
        # set up request object with account record
        req = ttftt_engine_context['req']
        req['account'] = account_protocol.account
        ttftt_engine_context['req'] = req

    directive = await ShowIfAuthDirective().on_field_execution(
        directive_args,
        next_resolver,
        parent_node,
        args,
        ttftt_engine_context,
        info,
    )
    assert bool(directive) == is_resolved
