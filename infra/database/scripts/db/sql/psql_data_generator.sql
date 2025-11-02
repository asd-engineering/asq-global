--																		CONFIGURATION

-- Remove output of NOTICE.
SET session client_min_messages TO WARNING;

--truncate:
TRUNCATE TABLE account RESTART IDENTITY CASCADE;
TRUNCATE TABLE account_organisation_role RESTART IDENTITY CASCADE;
TRUNCATE TABLE collection RESTART IDENTITY CASCADE;
TRUNCATE TABLE geo RESTART IDENTITY CASCADE;
TRUNCATE TABLE geo_place_json RESTART IDENTITY CASCADE;
TRUNCATE TABLE organisation RESTART IDENTITY CASCADE;
TRUNCATE TABLE organisation_reliability_rating RESTART IDENTITY CASCADE;
TRUNCATE TABLE organisation_bank RESTART IDENTITY CASCADE;
TRUNCATE TABLE venue RESTART IDENTITY CASCADE;
TRUNCATE TABLE venue_feature RESTART IDENTITY CASCADE;
TRUNCATE TABLE venue_service RESTART IDENTITY CASCADE;
TRUNCATE TABLE space RESTART IDENTITY CASCADE;
TRUNCATE TABLE space_configuration RESTART IDENTITY CASCADE;
TRUNCATE TABLE space_category RESTART IDENTITY CASCADE;
TRUNCATE TABLE space_feature RESTART IDENTITY CASCADE;
TRUNCATE TABLE space_venue_service RESTART IDENTITY CASCADE;
TRUNCATE TABLE space_availability RESTART IDENTITY CASCADE;
TRUNCATE TABLE working_time RESTART IDENTITY CASCADE;
TRUNCATE TABLE booking RESTART IDENTITY CASCADE;
TRUNCATE TABLE rel_booking_account RESTART IDENTITY CASCADE;
TRUNCATE TABLE "order"RESTART IDENTITY CASCADE;
TRUNCATE TABLE order_item RESTART IDENTITY CASCADE;
TRUNCATE TABLE image RESTART IDENTITY CASCADE;
TRUNCATE TABLE invoice restart identity cascade;
TRUNCATE TABLE event_notification restart identity cascade;
TRUNCATE TABLE task_queue restart identity cascade;
TRUNCATE TABLE seo_city restart identity cascade;
TRUNCATE TABLE seo_region restart identity cascade;
TRUNCATE TABLE rel_account_favorite_space restart identity cascade;
TRUNCATE TABLE rel_collection_social_media restart identity cascade;
TRUNCATE TABLE rel_organisation_collection restart identity cascade;
TRUNCATE TABLE venue_tag restart identity cascade;
TRUNCATE TABLE tag_translation restart identity cascade;
TRUNCATE TABLE tag restart identity cascade;
TRUNCATE TABLE feedback restart identity cascade;
TRUNCATE TABLE space_top restart identity cascade;
TRUNCATE TABLE vendor_payout restart identity cascade;

--temp
drop table if exists t_date_series;
drop table if exists t_order_item_agg_values;

--account
SET session my.vars.total_account = '2139';
SET session my.vars.factor_account_image = '0.8';
-- organisation <- account
SET session my.vars.factor_organisation = '0.05';
SET session my.vars.factor_organisation_collection = '0.05';
-- organisation_bank <- organisation
SET session my.vars.factor_organisation_bank = '0.5';
-- venue <- organisation
SET session my.vars.factor_venue = '1.5';
SET session my.vars.factor_venue_feature = '3';
SET session my.vars.factor_venue_services = '8';
SET session my.vars.factor_venue_tags = '1.5';
SET session my.vars.factor_venue_image = '4';
SET session my.vars.factor_venue_workingtime = '6';
SET session my.vars.factor_venue_booking = '.02';
-- space <- venue
SET session my.vars.factor_space = '2';
SET session my.vars.factor_space_configuration = '2.5';
SET session my.vars.factor_space_category = '2';
SET session my.vars.factor_space_feature = '5';
SET session my.vars.factor_space_venue_service = '12';
set session my.vars.factor_space_image = '5';
SET session my.vars.factor_space_booking = '0.6';
SET session my.vars.factor_space_availability = '0.15';
-- bespoke order item < order
SET session my.vars.factor_bespoke_order_item = '0.05';
--favorite space
SET session my.vars.factor_accounts_in_favorites = '0.3';
SET session my.vars.factor_spaces_in_favorites = '0.3';
SET session my.vars.max_repeat_accounts_in_favorites = '3';
SET session my.vars.max_repeat_spaces_in_favorites = '3';

-- Note: session is by default text. Always cast to numeric to cover all options.

--																		FUNCTIONS

-- select array_length('{1,1}'::int[], 1)
-- select cardinality('{1,1}'::int[])
-- coalesce(array_length(a, 1), 0)  or cardinality(a) ? <-- array_length has better performance
-- Randomly pick value from array
CREATE OR REPLACE function pg_temp.f_random_array(a anyarray)
    RETURNS anyelement AS $$
        select (a)[floor(random() * coalesce(array_length(a, 1), 0) + 1)]
    $$ language sql;


-- Random number with max value
CREATE OR REPLACE function pg_temp.f_random_number(minimum int, maximum int)
    returns int as $$
        select floor(random() * maximum + minimum)::int
    $$ language sql;


-- Random boolean with probability of `true`
CREATE OR REPLACE function pg_temp.f_random_boolean(probability float)
    returns boolean as $$
        select random() > probability
    $$ language sql;


-- Get random number by maximum value; mainly used for randomizing arrays
CREATE OR REPLACE function pg_temp.f_random_id(maximum int)
    returns int as $$
        select 1 + ( (random() * 25)::int) % maximum;
    $$ language sql;


-- Get future date as timestamp
create or replace function pg_temp.f_pick_random_future_date()
returns timestamptz as $$
    with _future_dates(future_dates) as (
        with dates as (
            select	generate_series(
                        date_trunc('hour', now()) + round(date_part('minute', now()) / 30) * interval '30 min',
                        now() + interval '1 month',
                        '30 minutes'::interval
                    ) as "day"
        )
        select  array_agg(d."day")
        from	dates d
        where	extract(hour from d."day") < 23
    )
    select pg_temp.f_random_array(future_dates) from _future_dates;
$$ language sql;


create temp table if not exists t_date_series
(
    id serial,
    future_date timestamptz,
    day_number int,
    minute_of_day int
);

insert into t_date_series(future_date, day_number, minute_of_day)
select  future_date
,	    extract(isodow from future_date) as day_number
,	    extract(minute from future_date) + extract(hour from future_date) * 60 as minute_of_day
from    (
        select  generate_series(
                    date_trunc('hour', now()) + date_part('minute', now())::int / 30 * interval '30 minutes'
                ,   now() + interval '1 month'
                ,   '30 minutes'::interval
                ) as future_date
        ) gen
;

-- analyze t_date_series;

-- Get random future date as timestamp (considering the venue working time schedule)
-- With providing the space_id you'll get the random timestamp inside the venue working time schedule
CREATE OR REPLACE function pg_temp.f_pick_random_booking_start(_reference_id int, _reference_type text)
returns timestamptz as $$
    with _venue_schedule as (
        select	w.week_day
            ,	w.open_time
            ,	w.close_time
        from    working_time w
        where w.venue_id =
                case
                    when _reference_type = 'SPACE'
                    then  (select venue_id from "space" where space_id = _reference_id)
                    else _reference_id end
    ),
    _filtered_schedule_dates(future_dates) as (
        select	array_agg(future_date) as future_dates
        from 	t_date_series, _venue_schedule
        where
                t_date_series.day_number = _venue_schedule.week_day
        and     t_date_series.minute_of_day > _venue_schedule.open_time
        and     t_date_series.minute_of_day < _venue_schedule.close_time
    )
    select pg_temp.f_random_array(future_dates) from _filtered_schedule_dates
$$ language sql;


-- Get random future date as timestamp (considering the venue working time schedule)
-- With providing the space_id and booking_start you'll get the random timestamp inside the venue working time schedule
CREATE OR REPLACE function pg_temp.f_pick_random_booking_end(_reference_id int, _reference_type text, _booking_start timestamptz)
returns timestamptz as $$
    -- get venue working time schedule
    with _venue_schedule as (
        select  w.week_day
        ,	    w.close_time
        from    working_time w
        where   w.venue_id =
                    case when _reference_type = 'SPACE'
                    then (select venue_id from "space" where space_id = _reference_id)
                    else _reference_id end
    ),
    -- generate a set of future dates with 30 minutes interval starting from the booking start
    _generated_future_dates(_date) as (
        select  generate_series(
                    date_trunc('hour', _booking_start)::timestamptz
                    +
                    date_part('minute', _booking_start)::int / 30 * interval '30 minutes'
                ,   _booking_start + interval '12 hours'
                ,   '30 minutes'::interval
                )
    ),
    -- from generated future dates filter only those where:
    _filtered_schedule_dates(future_dates) as (
        select	array_agg(_date)
        from 	_generated_future_dates, _venue_schedule
        -- week day equals one of the venue working time week days
        where	extract(isodow from _date) = _venue_schedule.week_day
        -- total minutes from midnight is less than venue closing time at this day
        and     (extract(epoch from _date::timestamp - _date::date ) / 60)::int < _venue_schedule.close_time
        -- the date is greater than the booking start date
        and     _date > _booking_start
        -- the date is in the same day as booking start
        and     date(_date) = date(_booking_start)
    )
    -- select random date from the filtered set
    select	pg_temp.f_random_array(future_dates)
    from	_filtered_schedule_dates
$$ language sql;


-- Generator company names
CREATE OR REPLACE function pg_temp.f_company_name(generator int)
    returns text as $$
        SELECT concat_ws(' ',name_first, name_last) as generated
        FROM (
            SELECT string_agg(x,'')
            FROM (
                select start_arr[ pg_temp.f_random_id(14) ]
                FROM
                (
                    select '{private, space, venue, room, meet, work, train, collab, we, locate, collect, gather, rent, office, pro-}'::text[] as start_arr
                ) syllarr,
                -- need 3 syllabes, and force generator interpretation with the '*0' (else 3 same syllabes)
                generate_series(1, 2 + (generator*0))
            ) AS pre(x)
        ) AS comp_name_first(name_first),
        (
            SELECT x[ pg_temp.f_random_id(14) ]
            FROM (
                select '{Ltd,& Co,SARL,SA,Gmbh,United,Brothers,& Sons,International,Ext,Worldwide,Global,B.V.,N.V.}'::text[]
            ) AS suffix(x)
        ) AS comp_name_last(name_last)
    $$ language sql;


--Return a random id sample based on table, key, limit
--Example query: SELECT * FROM pg_temp.pg_temp.f_random_sample('account', 'account_id', 800);
CREATE OR REPLACE FUNCTION pg_temp.f_random_sample(_table regclass, _column text,_limit int = 1000, _all text = '' ,_gaps real = 1.03)
  RETURNS TABLE (id int) AS
$func$
DECLARE
   _surplus  int := _limit * _gaps;
   _estimate int := (           -- get current estimate from system
      SELECT c.reltuples * _gaps
      FROM   pg_class c
      WHERE  c.oid = _table::regclass);
BEGIN
   RETURN QUERY
   execute format('WITH RECURSIVE random_pick AS (
      SELECT *
      FROM  (
         SELECT 1 + trunc(random() * '|| _estimate ||')::int
         FROM   generate_series(1, '|| _surplus ||' ) g
         LIMIT  '|| _surplus ||'           	-- hint for query planner
         ) r (_id)
      JOIN (select '|| _column ||' from '|| _table ||') t on t.'|| _column ||'=_id        -- eliminate misses
      UNION '|| _all ||' -- eliminate dupes
      SELECT *
      FROM  (
         SELECT 1 + trunc(random() * '|| _estimate ||')::int
         FROM   random_pick        			-- just to make it recursive
         LIMIT  '|| _limit ||'             	-- hint for query planner
         ) r (_id)
      JOIN (select '|| _column ||' from '|| _table ||') t on t.'|| _column ||'=_id        -- eliminate misses
   )
   SELECT _id
   FROM   random_pick
   LIMIT  '|| _limit ||'');
END
$func$  LANGUAGE plpgsql VOLATILE ROWS 1000;


--																  MOCKING DATA

SET session_replication_role = 'replica'; --performance_trick ignore foreign key constraint


--																	TAGS
insert into tag(importance)
values (5), (5), (5), (3), (10), (10), (10), (6), (7), (1);

insert into tag_translation(tag_id, nl, en)
values
    (1, 'Trainingsruimte', 'Training Room'),
    (2, 'Inspirerend Vergaderen', 'Inspiring Meeting'),
    (3, 'Goed Bereikbaar', 'Easy to reach'),
    (4, 'Vergaderruimte', 'Meeting Room'),
    (5, 'Kantoorruimte', 'Office Space'),
    (6, 'Flexplek', 'Flex Desk'),
    (7, 'Werkplek', 'Workplace'),
    (8, 'Vergaderzaal', 'Meeting Hall'),
    (9, 'Kantoor', 'Office'),
    (10, 'Werkplekken', 'Workplaces');


--																	USER
WITH settings(account_total) as (
        values(
            current_setting('my.vars.total_account')::numeric
        )
    ),
    account_factory AS (
      select
        'person_' || id || '@asq.global' as email
        ,	left(md5(id::text), pg_temp.f_random_number(5, 5)) as first_name
        ,	right(md5(id::text), pg_temp.f_random_number(5, 8)) as last_name
        ,	NULL as phone
        ,	pg_temp.f_random_array('{EN,NL}'::text[]) as locale
        ,	pg_temp.f_random_array('{false,true}'::text[])::boolean as is_subscribed
        ,	'{}'::json as social_networks
        ,	true as email_verified
        ,	false as phone_verified
        ,	false as is_pending_update
        ,   'BOOKER'::accountstates as account_state
      FROM  settings, generate_series(1, settings.account_total) id
    )
INSERT INTO account
    (email
    , first_name
    , last_name
    , phone
    , is_subscribed
    , locale
    , social_networks
    , email_verified
    , phone_verified
    , is_pending_update
    , account_state
    , event_permissions)
select
    email
    , first_name
    , last_name
    , phone
    , is_subscribed
    , locale
    , social_networks
    , email_verified
    , phone_verified
    , is_pending_update
    , account_state
    , jsonb_build_object(
        'ALLOWED_TO_ACTIVATE_SPACES_WITHOUT_SYNC', true,
        'ALLOWED_TO_SET_SPACE_BOOKING_TYPES', true,
        'ALLOWED_TO_CANCEL_PAID_BOOKINGS_AS_VENDOR', true
    )
from account_factory
ON CONFLICT DO NOTHING;


--														REL ACCOUNT EVENT
insert into rel_account_event(account_id, event_id, is_enabled)
select  a.account_id
,       e.event_id
,       true
from    account a
,       "event" e
where   e.event_name not in (
            'admin_added',
            'admin_removed',
            'email_token_generated',
            'offer_accepted',
            'payout_failure',
            'phone_verification',
            'signup_email_verification',
            'team_membership_invitation',
            'welcome_email'
        )
on conflict do nothing;


--														ACCOUNT IMAGES (AVATARS)

WITH settings(total_records, max_account_id) as (
    values(
        (select count(*) from account) * current_setting('my.vars.factor_account_image')::numeric,
        (select count(*) from account)::int
    )
),
account_image_factory(entity_id, entity_type, "order", arr_images) as (
    select	pg_temp.f_random_number(1, settings.max_account_id)
    ,		'ACCOUNT'::imageentitytypes
    ,		0
	,		array[
	            'https://media.asq.global/examples/feedback/male/image-lorem-face-4175_7V1wHott2.jpg',
	            'https://media.asq.global/examples/feedback/male/image-lorem-face-6310_wNJ9C36A6.jpg',
	            'https://media.asq.global/examples/feedback/male/image-lorem-face-2496_38pSnhRtt.jpg',
	            'https://media.asq.global/examples/feedback/female/image-lorem-face-1948_5LjtreglC.jpg',
	            'https://media.asq.global/examples/feedback/female/image-lorem-face-5093_HEIHTOmCr.jpg',
	            'https://media.asq.global/examples/feedback/female/image-lorem-face-1512_pWcs-9NXpL.jpg'
	        ]
    from 	settings, generate_series(1, settings.total_records)
)
insert into image (entity_id, entity_type, "order", image_url)
select	entity_id
,		entity_type
,		"order"
,		pg_temp.f_random_array(arr_images)::text
from 	account_image_factory
on conflict do nothing;


--																		GEO
set session_replication_role = 'origin';  -- enable trigger to set seo regions and cities
insert into geo(
    place_id
,   longitude
,   latitude
,   city
,   street
,   street_number
,   region
,   address
,   postal_code
,   country_code
,   geom
)
select  place_id
,       longitude
,       latitude
,       city
,       street
,       street_number
,       region
,       address
,       postal_code
,       'NL' as country_code
,       ST_SetSRID(ST_MakePoint(longitude, latitude), 4326) as geom
from    ext.geo_mock
on conflict do nothing;
set session_replication_role = 'replica'; -- disable triggers

-- Analyze tables to prepare indexes for next CTE.
analyze account;
analyze geo;

--																	ORGANISATION
WITH settings(max_org_records) as (
        values(
            (current_setting('my.vars.total_account')::int * current_setting('my.vars.factor_organisation')::numeric)::int
        )
    ),
    organisation_factory as (
        -- sample the user_accounts
        with account_real as (
            select  account_id
            ,	    email
            ,	    ROW_NUMBER () OVER (ORDER BY 1) as ranked -- for join, account_id
            from    account
            where   account_id in (
                select  distinct id as account_id
                from    settings
                ,       pg_temp.f_random_sample('account', 'account_id', settings.max_org_records)
            )
        ),
        -- sample the geo_ids
        geo_real as (
            select  id as geo_id
            ,       ROW_NUMBER () OVER (ORDER BY 1) as ranked -- for join, geo_id
            from    settings
            ,       pg_temp.f_random_sample('geo', 'geo_id', settings.max_org_records, 'ALL')
        ),
        _factory as (
            select distinct
                case
                    when pg_temp.f_random_id(20) > 1 then 'PUBLIC' 	-- random_id used for hit_chance
                    else 'PRIVATE'
                end as organisation_type
                , pg_temp.f_company_name(3) as organisation_name
                , floor(70000000 + random() * 7000000 + settings.max_org_records)::varchar as coc 		-- need to build fdw for ths
                , 'NL123456789B01' as vat_number
                , 21 as vat_rate
                , true as is_finance_coc_geo -- refers to coc_address_geo_id or to e-mail? is_finance_default_geo?
                , 10 as service_fee
                ,	ROW_NUMBER () OVER (ORDER BY floor(70000000 + random() * 70000000 + settings.max_org_records)::varchar ) as ranked -- for join
            FROM settings, generate_series(1, settings.max_org_records)
        ),
        organisation_zip as (
            select
                account_id
                , email as finance_email
                , geo_id as coc_geo_id
                , geo_id as finance_geo_id
                , g.ranked as ranked
            from account_real a
            join geo_real g on g.ranked=a.ranked
        )
        select
            f.organisation_type
            , f.organisation_name
            , f.coc
            , o.coc_geo_id
            , f.vat_number
            , f.vat_rate
            , f.is_finance_coc_geo
            , o.finance_geo_id
            , o.finance_email
            , f.service_fee
        from _factory f
        left join organisation_zip o on o.ranked=f.ranked
    )
insert into organisation (
      organisation_type
    , organisation_name
    , coc
    , coc_geo_id
    , vat_number
    , vat_rate
    , is_finance_coc_geo
    , finance_geo_id
    , finance_email
    , service_fee
)
select
    organisation_type::organisationtypes
    , organisation_name
    , coc
    , coc_geo_id
    , vat_number
    , vat_rate
    , is_finance_coc_geo
    , finance_geo_id
    , finance_email
    , service_fee
from organisation_factory
on conflict do nothing;

--prepare organisation index
analyze organisation;


--												ORGANISATION RELIABILITY RATING
insert into organisation_reliability_rating(organisation_id, score)
select  o.organisation_id
-- insert random score from 2 to 10 with step 2 (changes of the score 2 is 20%, 4 and 6 is 40%, 8 and 10 is 40%)
,       (floor(random() * 5) + 1) * 2
from    organisation o
on conflict do nothing;


--															COLLECTION
set session_replication_role = 'origin'; -- need for collection hash and slug trigger

with settings(total_records, max_organisation_id) as (
    values(
        (select count(*) from organisation) * current_setting('my.vars.factor_organisation_collection')::numeric,
        (select count(*) from organisation)::int
    )
)
insert into collection(collection_name, promo_text, about_us, website)
select  o.organisation_name
,       '{"en": "English promo text", "nl": "Dutch promo text"}'::jsonb
,       '{"en": "About us in English", "nl": "About us in Dutch"}'::jsonb
,       'https://asq.global'
from    (
            select  pg_temp.f_random_number(1, settings.max_organisation_id) as organisation_id
            from settings, generate_series(1, settings.total_records)
        ) gen
join    organisation o on o.organisation_id = gen.organisation_id
on conflict do nothing;

set session_replication_role = 'replica'; -- disable triggers

--prepare organisation index
analyze collection;


--                                                    REL_ORGANISATION_COLLECTION
insert into rel_organisation_collection(collection_id, organisation_id)
select  c.collection_id
,	    o.organisation_id
from    collection c
join    organisation o on c.collection_name = o.organisation_name
on conflict do nothing;


--                                                 REL_COLLECTION_SOCIAL_MEDIA
insert into rel_collection_social_media(collection_id, social_media_id, social_media_link)
select  c.collection_id
,       sm.social_media_id
,       'https://www.instagram.com/organisation_page'
from    collection c
,       social_media sm
on conflict do nothing;


--														COLLECTION IMAGES
insert into image(entity_id, entity_type, "order", image_url)
select  c.collection_id
,       'ORGANISATION'::imageentitytypes
,       0
,       'https://media.asq.global/examples/venue/1_3STb78KM0.jpg'
from    collection c
on conflict do nothing;


--                                                          ORGANISATION_BANK
WITH settings(total_records, max_organisation_id) as (
    values(
        (select count(*) from organisation) * current_setting('my.vars.factor_organisation_bank')::numeric,
        (select count(*) from organisation)::int
    )
)
insert into organisation_bank (organisation_id, bank_ascription, iban, account_type, is_joined_account, country_name, is_active)
select      gen.organisation_id
,	        o.organisation_name
,           'NL59INGB0748545824'
,           'ORGANISATION'
,           true
,           'Netherlands'
,           random() > 0.1  -- 10% possibility of false
from        settings
,           (
                select  pg_temp.f_random_number(1, settings.max_organisation_id) as organisation_id
                from settings, generate_series(1, settings.total_records)
            ) gen
join        organisation o on o.organisation_id = gen.organisation_id
order by random() --shuffle the data
ON CONFLICT DO NOTHING;

--															ACCOUNT_ORGANISATION_ROLE
insert into account_organisation_role
    (account_id,
    organisation_id,
    role_id)
select
    account_id
    ,	o.organisation_id
    ,	1 as role_id -- owner
from organisation o
join account a on a.email=o.finance_email
ON CONFLICT DO nothing;

SET session_replication_role = 'origin'; -- Triggers enabled

-- Correct accounts that are actually a vendor
update account a
set    account_state = 'VENDOR'
from   account_organisation_role aor
where  aor.account_id=a.account_id;


SET session_replication_role = 'replica';
-- set 2 default administrators
with cte as (
   select account_id
   from   account
   where account_state != 'VENDOR'
   limit  2
   )
update account a
set    is_admin = true
from   cte
where  a.account_id = cte.account_id;

SET session_replication_role = 'origin';
-- Create few vendors that changed state to BOOKER
WITH cte AS (
   select account_id
   from account_organisation_role
   limit 5
   )
update account a
set    account_state = 'BOOKER'
FROM   cte
WHERE  cte.account_id = a.account_id;


--																		VENUE
WITH settings(venue_total, org_total, max_mock_venue, geo_total) as (
        values(
            (select count(*) from organisation) *  current_setting('my.vars.factor_venue')::numeric
            ,	(select count(*) from organisation)::int
            ,	(select count(*) from ext.venue_mock )::int
            ,   (select count(*) from geo)::int
        )
    ),
    venue_factory AS (
            select
                venue_name
                ,	venue_description
                ,	pg_temp.f_random_number(1, settings.geo_total::int) as geo_id
                ,	pg_temp.f_random_number(1, settings.org_total::int) as organisation_id
                ,	pg_temp.f_random_array('{false,true}'::text[])::boolean as allow_customer_catering
                ,	pg_temp.f_random_array ('{BUSINESS, SOCIAL}'::text[])::venuetype as venue_type
                ,	'Contact name' as contact_name
                ,	'+31638060874' as contact_phone
                ,	'xxx@asq.global' as contact_email
            from settings, (
                select
                    pg_temp.f_random_number(1, settings.max_mock_venue) as venue_id
                    from settings, generate_series(1, settings.venue_total)
            ) gen
            left join ext.venue_mock ev on ev.venue_id=gen.venue_id
    )
insert into venue(
    venue_name
    ,	venue_description
    ,	geo_id
    ,	organisation_id
    ,	allow_customer_catering
    ,	contact_name
    ,	contact_phone
    ,	contact_email
    ,   venue_type
)
select  venue_name
,	    venue_description
,	    geo_id
,	    organisation_id
,	    allow_customer_catering
,	    contact_name
,	    contact_phone
,	    contact_email
,       venue_type
from    venue_factory
on conflict do nothing;

-- update venue activation status
update  venue v
set     is_active = true
where   v.venue_id % 13 != 0; -- every 13th venue is inactive


--														VENUE IMAGES
WITH settings(venue_total, venue_image_max, arr_images) as (
    values(
        (select count(*) from venue)::int
    ,	((select count(*) from venue) *  current_setting('my.vars.factor_venue_image')::numeric)::int
    ,	array[
            'https://media.asq.global/examples/venue/5_zo6f3pod6.jpg',
            'https://media.asq.global/examples/venue/3__910II_QG.jpg',
            'https://media.asq.global/examples/venue/4_jszKIV5tP9.jpg',
            'https://media.asq.global/examples/venue/1_3STb78KM0.jpg',
            'https://media.asq.global/examples/venue/2_oeu5dMy8n.jpg'
        ]
    )
),
venue_image_factory AS (
    select  pg_temp.f_random_number(1, settings.venue_total) as entity_id
    ,	    'VENUE'::imageentitytypes as entity_type
    ,	    0 as "order"
    ,	    pg_temp.f_random_array(settings.arr_images)::text as image_url
    from settings, (
        select  pg_temp.f_random_number(1, settings.venue_total) as venue_id
        from    settings, generate_series(1, settings.venue_image_max)
    ) gen
)
insert into image (entity_id, entity_type, "order", image_url)
select  entity_id, entity_type, "order", image_url
from    venue_image_factory
on conflict do nothing;

-- fix venue images ordering
update 	image i
set 	"order" = t.rownumber
from 	(
   			select 	image_id, entity_id, row_number() over (partition by entity_id order by entity_id) - 1 as rownumber
   			from 	image
   			where	entity_type = 'VENUE'
) t
where 	t.image_id = i.image_id;

SET session_replication_role = 'replica'; -- Triggers disabled

--prepare venue index
analyze venue;


--													WORKING_TIME
WITH settings(venue_total, venue_workingtime_max) as (
        values(
            (select count(*) from venue)::int
            ,	((select count(*) from venue) *  current_setting('my.vars.factor_venue_workingtime')::numeric)::int
        )
    )
insert into working_time(venue_id, week_day, open_time, close_time)
select  gen.venue_id
,	    pg_temp.f_random_array(array[1, 2, 3, 4, 5, 6, 7]) as week_day
,	    pg_temp.f_random_array(array[540, 570, 600]) as open_time
,	    pg_temp.f_random_array(array[1080, 1110, 1140, 1170, 1200, 1230, 1260, 1290, 1320]) as close_time
from settings, (
    select  pg_temp.f_random_number(1, settings.venue_total) as venue_id
    from    settings
   ,        generate_series(1, settings.venue_workingtime_max)
) gen
-- Group by de-duplicates the weekday number (cannot have 2 Mondays in 1 week)
group by venue_id, pg_temp.f_random_array(array[1, 2, 3, 4, 5, 6, 7])
on conflict do nothing;

-- delete bad generated working time records
delete from working_time wt
where       wt.open_time is null
or          wt.close_time is null
or          wt.open_time > wt.close_time;

delete from venue v
where       v.venue_id not in (
                select venue_id from working_time
            );

analyze working_time;


--														VENUE_FEATURE
WITH settings(total_records, max_feature_id, max_venue_id) as (
        values(
            (select count(*) from venue) * current_setting('my.vars.factor_venue_feature')::numeric
            ,	(select count(*) from feature)::int
            ,	(select count(*) from venue)::int
        )
    )
insert into venue_feature
    (venue_id
    ,	feature_id)
select
    gen.venue_id
    ,	gen.feature_id
from settings, (
    select
        pg_temp.f_random_number(1, settings.max_venue_id) as venue_id
        ,	pg_temp.f_random_number(1, settings.max_feature_id) as feature_id
    from settings, generate_series(1, settings.total_records)
) gen
order by random()
on conflict do nothing;

-- delete bad generated venue feature records
delete from venue_feature
where       venue_id not in (select venue_id from venue);

analyze venue_feature;


--														VENUE_TAG
WITH settings(total_records, max_tag_id, max_venue_id) as (
        values(
            (select count(*) from venue) * current_setting('my.vars.factor_venue_tags')::numeric
            ,	(select count(*) from tag)::int
            ,	(select count(*) from venue)::int
        )
    )
insert into venue_tag(venue_id,	tag_id, is_active)
select gen.venue_id, gen.tag_id, gen.is_active
from settings
,   (
        select  pg_temp.f_random_number(1, settings.max_venue_id) as venue_id
        ,	    pg_temp.f_random_number(1, settings.max_tag_id) as tag_id
        ,       random() < 0.5 as is_active
        from settings, generate_series(1, settings.total_records)
) gen
order by random() --shuffle the data
ON CONFLICT DO NOTHING;

-- delete bad generated venue tag records
delete from venue_tag
where       venue_id not in (select venue_id from venue);

analyze venue_tag;


--													VENUE_SERVICES
WITH settings(total_records, max_service_id, max_venue_id, arr_price) as (
        values(
            (select count(*) from venue) * current_setting('my.vars.factor_venue_services')::numeric
            ,	(select count(*) from system_service)::int
            ,	(select count(*) from venue)::int
            ,	array['0','0','0','5','8','10','12','15']
        )
    )
insert into venue_service(
    venue_id
,   system_service_id
,   price
,   vat_rate
,   description
,   is_inventory_enabled
,   is_enabled
,   max_inventory
,   is_on_demand
,   venue_service_order_type
,   is_mandatory
)
select  venue_id
,       vs.system_service_id
,       case when vs.is_on_demand then vs.price else 0 end as price
,       vs.vat_rate
,       vs.description
,       case when vs.is_on_demand then vs.is_inventory_enabled else false end as is_inventory_enabled
,       vs.is_enabled
,       case when vs.is_on_demand then vs.max_inventory else 0 end as max_inventory
,       vs.is_on_demand
,       case when vs.order_type = 'PER_ITEM_OR_PER_HOUR'
            then pg_temp.f_random_array('{PER_ITEM,PER_HOUR}'::text[])::orderitemtypes
        else vs.order_type
        end
,       false as is_mandatory
from (
    select  gen.venue_id
    ,       gen.system_service_id
    ,       gen.price
    ,       case when gen.system_service_id in (1, 19, 20, 21, 22, 23, 24, 25, 26) then 9 else 21 end vat_rate
    ,       '' as description
    ,       gen.is_inventory_enabled
    ,       true as is_enabled
    ,       case when gen.is_inventory_enabled is true then gen.max_inventory else 0 end as max_inventory
    ,	    case --on demand is not always allowed
                when s.allow_on_demand then gen.is_on_demand
                when s.is_always_on_demand then true
            else false end as is_on_demand
    ,       s.order_type
    from settings, (
        select  pg_temp.f_random_number(1, settings.max_venue_id) as venue_id --randomize id
        ,	    pg_temp.f_random_number(1, settings.max_service_id) as system_service_id --randomize id
        ,	    pg_temp.f_random_array(settings.arr_price)::int as price
        ,	    pg_temp.f_random_array('{false,true}'::text[])::boolean as is_inventory_enabled
        ,	    pg_temp.f_random_array('{false,true}'::text[])::boolean as is_on_demand
        ,	    pg_temp.f_random_number(1,5) as max_inventory
        from    settings, generate_series(1, settings.total_records)
    ) gen
    join system_service s on s.system_service_id=gen.system_service_id -- join service to correct restrictions
) vs
on conflict do nothing;

-- delete bad generated venue service records
delete from venue_service
where       venue_id not in (select venue_id from venue);

analyze venue_service;


--														SPACE
set session_replication_role = 'origin'; -- enable triggers to set space_seo records
with settings (
    total_records
,   max_venue_id
,   arr_booking_limit
,   arr_cancellation_th
,   arr_book_before_min_th
,   arr_host_approval_th
,   arr_half_to_short
,   arr_half_to_day_growth
,   arr_day_to_full_day_growth
,   arr_service_break
) as (
    values (
        ((select count(*) from venue) * current_setting('my.vars.factor_space')::numeric)::int
    ,   (select count(*) from venue)::int
    ,   array[0,0,0,0,0,0,0,2,3,4,5,6,10]
    ,   array[24,36,48,72,96] -- arr_cancellation_th
    ,   array[1,8,12,24,36,48,72] -- arr_book_before_min_th
    ,   array[1,3,6,12,24,48] -- arr_host_approval_th
    ,   array[0.7,0.8] -- arr_half_to_short
    ,   array[1.3,1.3,1.4,1.4,1.5,1.5,1.6,1.7,1.8,2] -- arr_half_to_day_growth
    ,   array[1.2,1.2,1.3,1.3,1.4,1.4] -- arr_day_to_full_day_growth
    ,   array[0,0,15,30,30,45,60] -- arr_service_break
))
    insert into space(
        venue_id
    ,   space_name
    ,   internal_name
    ,   space_description
    ,   space_reference
    ,   access_instructions
    ,   booking_limit
    ,   space_size
    ,   has_discount
    ,   discount_percentage
    ,   discount_description
    ,   wifi_name
    ,   wifi_code
    ,   space_booking_type
    ,   cancellation_th
    ,   book_before_min_th
    ,   book_before_max_th
    ,   host_approval_th
    ,   short_day_price
    ,   half_day_price
    ,   day_price
    ,   full_day_price
    ,   preparation_time
    ,   service_break
    ,   space_url
    ,   is_afterpay_allowed
    ,   is_active
)
select
        gen.venue_id --	, left(md5(gen.venue_id::text), pg_temp.f_random_number(5, 18)) as space_name --vendor_reference
,       v.venue_name || ' #' || gen.venue_id || lpad(row_number() over (partition by gen.venue_id order by gen.venue_id)::text, 2, '0') as space_name
,       pg_temp.f_random_array (
            '{White,Blue,Red,Violet,Light,Cozy,Large,Big,Underground,Friendly,Green,Orange,Cool,Frosty}'::text[]
        )::text
        || ' ' ||
        pg_temp.f_random_array (
            '{Skyline Suite,Horizon Hall,Oasis Chamber,Summit Room,Pinnacle Parlor,Infinity Space,Thrive Theater}'::text[]
        )::text as internal_name
,       '' as space_description
,       gen.space_reference --as system_reference i.e. #101.
,       '' as access_instructions
,       pg_temp.f_random_array (arr_booking_limit) as booking_limit
,       pg_temp.f_random_array ('{15,20,25,30,35,40,45,50,100,150,200}'::text[])::int as space_size
,       pg_temp.f_random_array ('{false,true}'::text[])::boolean as has_discount
,       pg_temp.f_random_id (15) as discount_percentage
,       'You are eligible if...' as discount_description
,       'asq-guest' as wifi_name
,       '123456789' as wifi_code
,       pg_temp.f_random_array ('{DIRECT, MANUAL}'::text[])::spacebookingtypes as booking_type -- IF MANUAL THEN host_approval_th
,       pg_temp.f_random_array (arr_cancellation_th) as cancellation_th --cancellation 48 < now()
,       pg_temp.f_random_array (arr_book_before_min_th) as book_before_min_th --bookable 24 hours < now()
,       4320 as book_before_max_th
,       pg_temp.f_random_array (arr_host_approval_th) as host_approval_th --time for host to decide or auto reject booking
,       (gen.half_day_price * pg_temp.f_random_array (arr_half_to_short))::int as short_day_price --shorter then 4 hours; what about 3,5 hours then?
,       gen.half_day_price -- 4hrs
,       gen.day_price -- 8hrs
,       (gen.day_price * pg_temp.f_random_array (arr_day_to_full_day_growth))::int as full_day_price --12hrs
,       pg_temp.f_random_array (arr_service_break) as preparation_time
,       pg_temp.f_random_array (arr_service_break) as service_break
,       v.venue_url || '/' || gen.space_reference as space_url
,       pg_temp.f_random_array(array[true, false])
,       v.is_active
from    settings
,       (
            select  vg.venue_id
            ,       vg.venue_id::varchar || '0' || row_number() over (partition by vg.venue_id order by vg.venue_id) space_reference
            ,       vg.half_day_price
            ,       (vg.half_day_price * pg_temp.f_random_array (arr_half_to_day_growth))::int as day_price
            from    settings
            ,       ( -- generate the venue_id's
                        select  pg_temp.f_random_number (1, max_venue_id) as venue_id --randomize id
                        ,       pg_temp.f_random_number (80, 450) as half_day_price
                        from    settings
                        ,       generate_series(1, total_records)
                    ) vg
        ) gen
join    venue v on v.venue_id = gen.venue_id
on conflict do nothing;

set session_replication_role = 'replica'; -- disable triggers


--													SPACE_CONFIGURATION
with settings (
    total_records
,   max_configuration_id
,   max_space_id
,   arr_conf_price
) as (
    values (
        ((select count(*) from "space" ) * current_setting('my.vars.factor_space_configuration')::numeric)::int
    ,   (select count(*) from configuration)::int
    ,   (select count(*) from "space")::int
    ,   array[0,0,0,1,1] -- arr_conf_price
    )
)
    insert into space_configuration (space_id, configuration_id, is_default, configuration_price, min_guests, max_guests)
select      gen.space_id
,           gen.configuration_id
,           case when gen.ranked = 1 then true
            else false
            end as is_default
,           case when gen.ranked = 1 then 0
            else gen.configuration_price
            end as configuration_price
,           pg_temp.f_random_number (4, 8) as min_guests
,           pg_temp.f_random_number (10, 25) as max_guests
from        settings
,           ( -- partition by space_id; set rank 1 to is_default; only 1 configuration per space_id can be default
                select  _gen.space_id
                ,       _gen.configuration_id
                ,       _gen.configuration_price
                ,       row_number() over (partition by _gen.space_id order by _gen.space_id) as ranked
                from ( -- generate id's
            select  pg_temp.f_random_number (1, max_space_id) as space_id
            ,       pg_temp.f_random_number (1, max_configuration_id) as configuration_id
            ,       pg_temp.f_random_number (0, 15) * pg_temp.f_random_array (arr_conf_price) as configuration_price
            from    settings
            ,       generate_series(1, total_records)
            ) _gen
) gen
order by    random() --randomize index
on conflict do nothing;

-- security (if there is no default configurations generated - add one)
with _missing_spaces as (
    select count(case when sc.is_default then 1 end) as has_default, sc.space_id
	from space_configuration sc
	group by sc.space_id
),
_non_default_configurations as (
    select  distinct on (sc.space_id) sc.configuration_id, sc.space_id
    from    space_configuration sc
    where   sc.space_id in (select space_id from _missing_spaces where has_default = 0)
)
update  space_configuration sc
set     is_default = true
,       configuration_price = 0
from    _non_default_configurations n
where   sc.space_id = n.space_id
and     sc.configuration_id = n.configuration_id;

-- delete bad generated space configuration records
delete from "space"
where       space_id not in (select space_id from space_configuration);

analyze space_configuration;

-- fill the space's min_guests and max_guests columns correctly
update  "space" s
set     min_guests = (
            select  min(sc.min_guests)
            from    space_configuration sc
            where   sc.space_id = s.space_id
        )
,       max_guests = (
            select  max(sc.max_guests)
            from    space_configuration sc
            where   sc.space_id = s.space_id
        );


--														SPACE_CATEGORY
WITH settings(total_records, max_category_id, max_space_id) as (
        values(
            ((select count(*) from space) * current_setting('my.vars.factor_space_category')::numeric)::int
            ,	(select count(*) from category)::int
            ,	(select count(*) from space)::int
        )
    )
INSERT INTO space_category
    (space_id
    , category_id
    , has_mandatory)
select
    gen.space_id
    , gen.category_id
    , true as has_mandatory
from (
    select
        pg_temp.f_random_number(1, settings.max_space_id) as space_id
        ,	pg_temp.f_random_number(1, settings.max_category_id) as category_id
    from settings, generate_series(1, settings.total_records)
--	order by random()
) gen
on conflict do nothing;

-- delete bad generated space category records
delete from space_category
where       space_id not in (select space_id from space);

analyze space_category;


--													SPACE_FEATURE
WITH settings(total_records, max_feature_id, max_space_id) as (
        values(
            (select count(*) from space) * current_setting('my.vars.factor_space_feature')::numeric
            ,	(select count(*) from feature)::int
            ,	(select count(*) from space)::int
        )
    )
insert into space_feature
    (space_id
    ,	feature_id)
select distinct
    gen.space_id
    ,	gen.feature_id
from (
    select
        pg_temp.f_random_number(1, settings.max_space_id) as space_id
        ,	pg_temp.f_random_number(1, settings.max_feature_id) as feature_id
    from settings, generate_series(1, settings.total_records)
) gen
on conflict do nothing;

-- delete bad generated space feature records
delete from space_feature
where       space_id not in (select space_id from space);

analyze space_feature;


--												SPACE_VENUE_SERVICE
WITH settings(total_records, max_space_id) as (
    values(
        (select count(*) from space) * current_setting('my.vars.factor_space_venue_service')::numeric
    ,	(select count(*) from space)::int
    )
)
insert into space_venue_service(space_id, venue_service_id, label_id, is_present_in_space)
select      gen.space_id
,           vs.venue_service_id
,           1 as label_id
,           random()::int::boolean
from        (
                select  pg_temp.f_random_number(1, max_space_id) as space_id
                from    settings, generate_series(1, total_records)
            ) gen
join        "space" s on s.space_id = gen.space_id
join        venue v on v.venue_id = s.venue_id
join        venue_service vs on vs.venue_id = v.venue_id
join        system_service ss on ss.system_service_id = vs.system_service_id -- join service to correct restriction
where       ss.is_space is true
on conflict do nothing;


--														SPACE IMAGES
with settings(space_total, space_image_max, arr_images) as (
    values(
        (select count(*) from space)::int
    ,	((select count(*) from space) *  current_setting('my.vars.factor_space_image')::numeric)::int
    ,	array[
            'https://media.asq.global/examples/space/7_iG9adrgvj.jfif',
            'https://media.asq.global/examples/space/8_XM_RBN8qT.jfif',
            'https://media.asq.global/examples/space/6_vUDj8Nsdb.jpg',
            'https://media.asq.global/examples/space/5_rQdglcwV63.jpg',
            'https://media.asq.global/examples/space/2_NcvaDvBct.png',
            'https://media.asq.global/examples/space/3_GUqkZzESzR.jpg',
            'https://media.asq.global/examples/space/1_ZFZEkUNLN.jpg',
            'https://media.asq.global/examples/space/4_9JVMbgO97.jpg'
        ]
    )
),
space_image_factory as (
    select	pg_temp.f_random_number(1, settings.space_total) as entity_id
    ,		'SPACE'::imageentitytypes as entity_type
    ,		0 as "order"
	,		pg_temp.f_random_array(settings.arr_images)::text image_url
    from settings, (
        select	pg_temp.f_random_number(1, settings.space_total) as space_id
        from 	settings, generate_series(1, settings.space_image_max)
    ) gen
)
insert into image (entity_id, entity_type, "order", image_url)
select	entity_id, entity_type, "order", image_url
from 	space_image_factory
on conflict do nothing;

-- fix space images ordering
update 	image i
set 	"order" = t.rownumber
from 	(
   			select 	image_id, entity_id, row_number() over (partition by entity_id order by entity_id) - 1 as rownumber
   			from 	image
   			where	entity_type = 'SPACE'
) t
where 	t.image_id = i.image_id;

--													SPACE AVAILABILITY
with settings(space_total, space_availability_max) as (
    values(
        (select count(*) from "space")::int,
        ((select count(*) from "space") *  current_setting('my.vars.factor_space_availability')::numeric)::int
    )
)
insert into space_availability (space_id, slot_from, slot_to, is_opened)
select  gen.space_id
,       gen.slot_from
,       gen.slot_from + interval '1 hour' * pg_temp.f_random_number(1, 3)
,       random() > 0.65
from    settings
,       (
            select  pg_temp.f_random_number(1, settings.space_total) as space_id
            ,       pg_temp.f_pick_random_future_date () as slot_from
            from    settings
            ,       generate_series(1, settings.space_availability_max)
) gen
on conflict do nothing;

--prepare space_availability index
analyze space_availability;

--													COUPON
insert into coupon(
    venue_id, coupon_code, starts_from, discount_percentage, is_active, is_multi_use, usage_limit
)
select      v.venue_id
,           concat('test', v.venue_id::varchar)
,           now()
,           (array[50, 100])[floor(random() * 2 + 1)::int]
,           true
,           true
,           999
from        venue v
where       v.is_active is true
order by    random()
limit       3
on conflict do nothing;

insert into coupon(
    venue_id, space_id, coupon_code, starts_from, discount_percentage, is_active, is_multi_use, usage_limit
)
select      null
,           null
,           'Easter'
,           now()
,           (array[5, 10])[floor(random() * 2 + 1)::int]
,           true
,           true
,           999
on conflict do nothing;

insert into coupon(
    venue_id, space_id, coupon_code, starts_from, discount_percentage, is_active, is_multi_use, usage_limit
)
select      null
,           null
,           'King'
,           now()
,           (array[5, 10])[floor(random() * 2 + 1)::int]
,           true
,           true
,           999
on conflict do nothing;

analyze coupon;

--													BOOKING
with settings(
    max_space_booking_records
,   max_space_id
,	max_venue_booking_records
,	max_venue_id
,   number_of_5_min_slots
,   arr_preparation_time
,   arr_cleaning_time
) as (
    values(
        ((select count(*) from account) * current_setting('my.vars.factor_space_booking')::numeric)::int
    ,	(select count(*) from space)::int
    ,	((select count(*) from account) * current_setting('my.vars.factor_venue_booking')::numeric)::int
    ,	(select count(*) from venue)::int
    ,   pg_temp.f_random_number(1, 96) -- number_of_5_min_slots (96 * 5 mins = 480 mins = 8 hours
    ,   array[10,15,20,30] --arr_preparation_time
    ,   array[10,15,20,30] --arr_cleaning_time
    )
)
insert into booking(
    booking_hash
,   venue_id
,   space_id
,   organisation_id
,   booking_start
,   booking_end
,   preparation_time
,   cleaning_time
,   week_number
,   day_number
,   slot_start
,   slot_end
,   attendees
,   reservation_time
,   order_cancellation_time
,   ts_reservation_end
,   booking_status
,   booking_type
,   offer_validity_time
,   meeting_name
,   booking_meta
)
select  case when gen.reference_type = 'SPACE' then substr(md5(random()::text), 0, 8) else substr(md5(random()::text), 0, 8) end as booking_hash
,       case when gen.reference_type = 'VENUE' then gen.reference_id end as venue_id
,       case when gen.reference_type = 'SPACE' then gen.reference_id end as space_id
,       gen.organisation_id
,       gen.booking_start
,       case
    	    when gen.reference_type = 'VENUE' then pg_temp.f_pick_random_booking_end(gen.reference_id, gen.reference_type , gen.booking_start)
    	    when gen.reference_type = 'SPACE' then pg_temp.f_pick_random_booking_end(gen.reference_id, gen.reference_type , gen.booking_start)
      	end as booking_end
,       pg_temp.f_random_array (arr_preparation_time) as preparation_time
,       pg_temp.f_random_array (arr_cleaning_time) as cleaning_time
,       extract('week' from gen.booking_start) as week_number
,       extract('isodow' from gen.booking_start)  -- day number of the week, ex. Monday is 1, Sunday is 7
,       gen.booking_start - interval '1 minute' * 30  -- 30 minutes before the actual booking start time
,       gen.booking_start + interval '1 minute' * 30 -- 30 minutes after the actual booking end time
,       gen.attendees
,       -- when booked event start is more than in 3 days, the reservation time is 4320 minutes
        case when ((extract(epoch from gen.booking_start - now()) / 3600) > 72) then 4320
        when ((extract(epoch from (gen.booking_start - now())) < 0)) then 30
        -- otherwise the reservation is set to the number of minutes before the events start
        else extract(epoch from (gen.booking_start - now())) / 60 end
,       case when gen.reference_type = 'SPACE' then (select cancellation_th from space where space_id = gen.reference_id)
    	else 96 -- might need tuning for venue bookings
    	end as order_cancellation_time
,       -- when booked event start is more than in 3 days, the reservation deadline is 3 days
        case when ((extract(epoch from gen.booking_start - now()) / 3600) > 72) then now() + interval '3 days'
        -- otherwise the reservation is set to the booking event start
        else gen.booking_start end
,       case when gen.booking_start < now() then 'PASSED'::bookingstatuses
        else pg_temp.f_random_array('{PENDING, PAID, CANCELLED}'::text[])::bookingstatuses
        end booking_status
,       case when gen.reference_type = 'SPACE' and ((select space_booking_type from space where space_id = gen.reference_id and space_id % 10 != 0) = 'DIRECT')
        then 'DIRECT'::bookingtypes
      	when gen.reference_type = 'SPACE' and ((select space_booking_type from space where space_id = gen.reference_id and space_id % 10 != 0) = 'MANUAL')
        then 'REQUEST'::bookingtypes
        else 'OFFER'
        end booking_type
,       case when gen.reference_type = 'SPACE' and ((select space_booking_type from space where space_id = gen.reference_id and space_id % 10 != 0) = 'DIRECT')
        then null
        when gen.reference_type = 'SPACE' and ((select space_booking_type from space where space_id = gen.reference_id and space_id % 10 != 0) = 'MANUAL')
        then null
        else 30
        end offer_validity_time
,       'Meeting name'
,       jsonb_build_object(
            'coupon', null,
            'venue_working_time', array_to_json(array_agg(row_to_json(wt))),
            'is_prospect_booking', false
        )
from (
    select  reference_type
    ,       _gen.reference_id
    ,       pg_temp.f_pick_random_booking_start(_gen.reference_id, _gen.reference_type) as booking_start
    ,       pg_temp.f_random_number(1, 50) as attendees
    ,       case -- acquire organisation_id
            when reference_type = 'VENUE' then (select organisation_id from venue where venue_id=_gen.reference_id)
            when reference_type = 'SPACE' then (
                select  v.organisation_id
                from    venue v
                join    "space" s on s.venue_id=v.venue_id
                where   s.space_id=_gen.reference_id
            ) else null
            end as organisation_id
    from (
        -- Create Space Id's
        select  pg_temp.f_random_number(1, max_space_id) as reference_id
        ,	    'SPACE' as reference_type
        from    settings
        ,       generate_series(1, max_space_booking_records)
        union all
        -- Create Venue Id's
        select  pg_temp.f_random_number(1, max_venue_id) as reference_id
        ,	    'VENUE' as reference_type
        from    settings
        ,       generate_series(1, max_venue_booking_records)
    ) _gen
) gen, settings
join lateral (  -- business hours of the booked space location
            select  _wt.week_day, _wt.open_time, _wt.close_time
            from    working_time _wt
            join    venue v on _wt.venue_id = v.venue_id
            join    "space" s on _wt.venue_id = s.venue_id
            where   _wt.venue_id = v.venue_id
            and     case when gen.reference_type = 'SPACE'
                    then s.space_id = gen.reference_id
                    else v.venue_id = gen.reference_id
                    end
        ) as wt on true
where   gen.booking_start is not null
and     pg_temp.f_pick_random_booking_end(gen.reference_id, gen.reference_type , gen.booking_start) is not null
group by gen.reference_id, gen.reference_type, gen.organisation_id, gen.booking_start, settings.arr_preparation_time,
        settings.arr_cleaning_time, gen.attendees
on conflict do nothing;

-- set correct slot_end values
update  booking
set     slot_start = booking_start - interval '1 minute' * preparation_time
,       slot_end = booking_end + interval '1 minute' * cleaning_time;

-- delete bad generated booking records
delete from booking where booking_start is null or booking_end is null;

analyze booking;


--														ORDER
with settings (
    max_order_records
,   arr_host_approval_deadline_hours
,   arr_order_cancellation_hours
,   arr_payment_expiration_intervals
) as (
    values (
        (select count(1) from booking)::int, -- max_order_records
        array[48,72,120,168,336], -- arr_host_approval_deadline_hours
        array[12,24,36,48,60,72], -- arr_order_cancellation_hours
        array[15,30,45,60,75,90] -- arr_payment_expiration_intervals
    )
)
insert into "order"(
        booking_id
    ,   order_status
    ,   order_subtotal
    ,   service_fee
    ,   service_fee_vat
    ,   service_fee_total
    ,   vat_total
    ,   order_total_vat_excl
    ,   order_total
    ,   refunded_total
    ,   ts_host_approval_dl
    ,   ts_order_cancellation_dl
    ,   order_state
    ,   ts_offer_validity_dl
    ,   ts_payment_expiration_dl
    ,   payment_link
    ,   order_dispute_th
    ,   ts_order_dispute_dl
    ,   order_meta)
select  b.booking_id
,       b.booking_status::varchar::orderstatuses
,       0.0::numeric -- to be calculated by the trigger function
,       0.0::numeric -- to be calculated by the trigger function
,       0.0::numeric -- to be calculated by the trigger function
,       0.0::numeric -- to be calculated by the trigger function
,       0.0::numeric -- to be calculated by the trigger function
,       0.0::numeric -- to be calculated by the trigger function
,       0.0::numeric -- to be calculated by the trigger function
,       0.0
,       case when b.booking_type = 'REQUEST' then
            b.booking_start - interval '1 hour' * pg_temp.f_random_array (settings.arr_host_approval_deadline_hours)
        end
        -- depends on the space cancellation_th field
,       b.booking_start - interval '1 hour' * 24
,       case when (b.booking_type = 'DIRECT' and b.booking_status = 'PENDING') then 'PAYMENT_PENDING'::orderstates
        when (b.booking_type = 'REQUEST' and b.booking_status = 'PENDING') then pg_temp.f_random_array ('{HOST_APPROVAL, CUSTOMER_APPROVAL, PAYMENT_PENDING}'::text[])::orderstates
        when b.booking_status in ('PASSED', 'PAID') then 'PAID'::orderstates
        when (b.booking_type = 'REQUEST' and b.booking_status = 'CANCELLED') then pg_temp.f_random_array ('{CLOSED_BY_CUSTOMER, CLOSED_BY_HOST}'::text[])::orderstates
        when (b.booking_type = 'DIRECT' and b.booking_status = 'CANCELLED') then 'CLOSED_BY_CUSTOMER'::orderstates
        when b.booking_status = 'EXPIRED' then 'EXPIRED'::orderstates
        when b.booking_type = 'OFFER' then 'CUSTOMER_APPROVAL'
        end
,       case when b.booking_type = 'OFFER' then now() + interval '1 hour' * pg_temp.f_random_array (settings.arr_payment_expiration_intervals) end
,       case when gen.order_state = 'PAYMENT_PENDING' then now() + interval '1 minute' * pg_temp.f_random_array (settings.arr_payment_expiration_intervals) end
,       case when b.booking_status in ('PASSED', 'PAID') then 'https://www.mollie.com/payscreen/select-method/7UhSN1zuXS'::varchar end
,       24
,       case when b.booking_status = 'PASSED' then b.booking_end at time zone 'utc' + interval '24 hours' end
,       '{}'::jsonb
from (
    select  pg_temp.f_random_array ('{PAID, HOST_APPROVAL, CUSTOMER_APPROVAL, PAYMENT_PENDING}'::text[])::orderstates as order_state
    ,       generate_series(1, s.max_order_records) booking_id
    from    settings s
) gen, settings, booking b
where   b.booking_id = gen.booking_id
on conflict do nothing;

-- set ts_host_approval_action and ts_host_decline columns
update  "order" o
set     ts_host_approval_action = (
            case when b.booking_type = 'REQUEST' and o.order_state not in ('HOST_APPROVAL', 'EXPIRED', 'CLOSED_BY_HOST')
                then o.ts_host_approval_dl - interval '1 hour' * 24
            end
        )
,       ts_host_decline_action = (
            case when b.booking_type = 'REQUEST' and o.order_state = 'CLOSED_BY_HOST'
                then o.ts_host_approval_dl - interval '1 hour' * 24
            end
        )
from    booking b
where   b.booking_id = o.booking_id;

analyze "order";

--                                                            INVOICE
set session_replication_role = 'origin';  -- triggers enabled

insert into invoice (invoice_type, order_id)
select      'PROOF_OF_PAYMENT'::invoicetypes
,           o.order_id
from        "order" o
on conflict do nothing;

insert into invoice (invoice_type, order_id)
select      'INVOICE'::invoicetypes
,           o.order_id
from        "order" o
join        booking b on o.booking_id = b.booking_id
where       b.booking_status = 'PASSED'::bookingstatuses
on conflict do nothing;

analyze invoice;

set session_replication_role = 'replica';  -- triggers disabled


--															  ORDER ITEM
--                                                        SPACE ORDER ITEMS
insert into order_item(
    order_id
    , booking_id
    , order_item_type
    , reference_id
    , order_item_price
    , service_fee_rate
    , service_fee
    , vat_rate
    , vat
    , order_item_total
    , quantity
    , order_item_status
    , payment_id
    , refund_id
)
select  o.order_id
,       b.booking_id
,       'SPACE'::bookingorderitemtypes
,       b.space_id
,       round(s.half_day_price::decimal, 2)
,       10
,       round((s.half_day_price * 0.10)::decimal, 2)
,       21
,       round((s.half_day_price * 0.21 + s.half_day_price * 0.10 * 0.21)::decimal, 2)
,       round((s.half_day_price + s.half_day_price * 0.10 + (s.half_day_price * 0.21 + s.half_day_price * 0.10 * 0.21))::decimal, 2)
,       1
,       (case when b.booking_status != 'PASSED' then b.booking_status else 'PAID' end)::text::orderitemstatuses
,       case when b.booking_status in ('PAID', 'PASSED') then 'tr_WDqYK6vllg' end
,       null
from    "order" o
join    booking b on b.booking_id = o.order_id
join    "space" s on b.space_id = s.space_id
where   b.space_id is not null
on conflict do nothing;

--                                                          VENUE ORDER ITEMS
insert into order_item(
    order_id
    , booking_id
    , order_item_type
    , reference_id
    , order_item_price
    , service_fee_rate
    , service_fee
    , vat_rate
    , vat
    , order_item_total
    , quantity
    , order_item_status
    , payment_id
    , refund_id
)
select  o.order_id
,       b.booking_id
,       'VENUE'::bookingorderitemtypes
,       b.venue_id
,       coalesce(
            (
                select  sum(s.half_day_price)
                from    "space" s
                join    booking b2 on s.venue_id = b2.venue_id
                where   b2.booking_id = b.booking_id
                group by s.venue_id
            ),
            0.0
        )::decimal
,       10
,       coalesce(
            (
                select  sum(s.half_day_price)
                from    "space" s
                join    booking b2 on s.venue_id = b2.venue_id
                where   b2.booking_id = b.booking_id
                group by s.venue_id
            ),
            0.0
        )::decimal * 0.10
,       21
,       coalesce(
            (
                select  sum(s.half_day_price)
                from    "space" s
                join    booking b2 on s.venue_id = b2.venue_id
                where   b2.booking_id = b.booking_id
                group by s.venue_id
            ),
            0.0
        )::decimal * 0.21 + coalesce(
            (
                select  sum(s.half_day_price)
                from    "space" s
                join    booking b2 on s.venue_id = b2.venue_id
                where   b2.booking_id = b.booking_id
                group by s.venue_id
            ),
            0.0
        )::decimal * 0.10 * 0.21
,       coalesce(
            (
                select  sum(s.half_day_price)
                from    "space" s
                join    booking b2 on s.venue_id = b2.venue_id
                where   b2.booking_id = b.booking_id
                group by s.venue_id
            ),
            0.0
        )::decimal + (
            coalesce(
            (
                select  sum(s.half_day_price)
                from    "space" s
                join    booking b2 on s.venue_id = b2.venue_id
                where   b2.booking_id = b.booking_id
                group by s.venue_id
            ),
            0.0
            )::decimal * 0.10
        ) + (
            coalesce(
            (
                select  sum(s.half_day_price)
                from    "space" s
                join    booking b2 on s.venue_id = b2.venue_id
                where   b2.booking_id = b.booking_id
                group by s.venue_id
            ),
            0.0
            )::decimal * 0.21 + coalesce(
            (
                select  sum(s.half_day_price)
                from    "space" s
                join    booking b2 on s.venue_id = b2.venue_id
                where   b2.booking_id = b.booking_id
                group by s.venue_id
            ),
            0.0
            )::decimal * 0.21 + coalesce(
                (
                select  sum(s.half_day_price)
                from    "space" s
                join    booking b2 on s.venue_id = b2.venue_id
                where   b2.booking_id = b.booking_id
                group by s.venue_id
            ),
            0.0
            )::decimal * 0.10 * 0.21
        )
,       1
,       (case when b.booking_status != 'PASSED' then b.booking_status else 'PAID' end)::text::orderitemstatuses
,       case when b.booking_status = 'PAID' then 'tr_WDqYK6vllg' end
,       null
from    "order" o
join    booking b on b.booking_id = o.order_id
join    venue v on b.venue_id = v.venue_id
where   b.venue_id is not null
on conflict do nothing;

--                                                        CONFIGURATION ORDER ITEMS
insert into order_item(
    order_id
    , booking_id
    , order_item_type
    , reference_id
    , order_item_price
    , service_fee_rate
    , service_fee
    , vat_rate
    , vat
    , order_item_total
    , quantity
    , order_item_status
    , payment_id
    , refund_id
)
select  o.order_id
,       b.booking_id
,       'CONFIGURATION'::bookingorderitemtypes
,       sc.configuration_id
,       sc.configuration_price::decimal
,       10
,       (sc.configuration_price * 0.10)::decimal
,       21
,       (sc.configuration_price * 0.21 + sc.configuration_price * 0.10 * 0.21)::decimal
,       (sc.configuration_price + sc.configuration_price * 0.10 + (sc.configuration_price * 0.21 + sc.configuration_price * 0.10 * 0.21))::decimal
,       1
,       (case when b.booking_status != 'PASSED' then b.booking_status else 'PAID' end)::text::orderitemstatuses
,       case when b.booking_status = 'PAID' then 'tr_WDqYK6vllg' end
,       null
from    "order" o
join    booking b on b.booking_id = o.order_id
join    "space" s on b.space_id = s.space_id
join    space_configuration sc on s.space_id = sc.space_id
where   b.space_id is not null
and     sc.is_default is true
on conflict do nothing;

--                                                      SPACE SERVICES ORDER ITEMS
insert into order_item(
    order_id
    , booking_id
    , order_item_type
    , reference_id
    , order_item_price
    , service_fee_rate
    , service_fee
    , vat_rate
    , vat
    , order_item_total
    , quantity
    , order_item_status
    , payment_id
    , refund_id
)
select  o.order_id
,       b.booking_id
,       'SERVICE'::bookingorderitemtypes
,       vs.system_service_id
,       vs.price::decimal
,       10
,       (vs.price * 0.10)::decimal
,       vs.vat_rate
,       (vs.price * vs.vat_rate / 100 + vs.price * 0.10 * 0.21)::decimal
,       (vs.price + vs.price * 0.10 + (vs.price * vs.vat_rate / 100 + vs.price * 0.10 * 0.21))::decimal
,       1
,       (case when b.booking_status != 'PASSED' then b.booking_status else 'PAID' end)::text::orderitemstatuses
,       case when b.booking_status = 'PAID' then 'tr_WDqYK6vllg' end
,       null
from    "order" o
join    booking b on b.booking_id = o.order_id
join    (select distinct on (space_id) * from space_venue_service) svs on svs.space_id = b.space_id
join    venue_service vs on svs.venue_service_id = vs.venue_service_id
where   b.space_id is not null
on conflict do nothing;

--                                                       VENUE SERVICES ORDER ITEMS
insert into order_item(
    order_id
    , booking_id
    , order_item_type
    , reference_id
    , order_item_price
    , service_fee_rate
    , service_fee
    , vat_rate
    , vat
    , order_item_total
    , quantity
    , order_item_status
    , payment_id
    , refund_id
)
select  o.order_id
,       b.booking_id
,       'SERVICE'::bookingorderitemtypes
,       vs.system_service_id
,       vs.price::decimal
,       10
,       (vs.price * 0.10)::decimal
,       vs.vat_rate
,       (vs.price * vs.vat_rate / 100 + vs.price * 0.10 * 0.21)::decimal
,       (vs.price + vs.price * 0.10 + (vs.price * vs.vat_rate / 100 + vs.price * 0.10 * 0.21))::decimal
,       1
,       (case when b.booking_status != 'PASSED' then b.booking_status else 'PAID' end)::text::orderitemstatuses
,       case when b.booking_status = 'PAID' then 'tr_WDqYK6vllg' end
,       null
from    "order" o
join    booking b on b.booking_id = o.order_id
join    (select distinct on (venue_id) * from venue_service) vs on vs.venue_id = b.venue_id
where   b.venue_id is not null
on conflict do nothing;

--                                                      BESPOKE SERVICES ORDER ITEMS
insert into order_item(
    order_id
    , booking_id
    , order_item_type
    , reference_id
    , order_item_price
    , service_fee_rate
    , service_fee
    , vat_rate
    , vat
    , order_item_total
    , quantity
    , order_item_status
    , payment_id
    , refund_id
    , order_item_name
)
select  o.order_id
,       b.booking_id
,       'CUSTOM'::bookingorderitemtypes
,       null
,       30.0::decimal
,       10
,       (30.0 * 0.10)::decimal
,       21
,       (30.0 * 0.21 + 30.0 * 0.10 * 0.21)::decimal
,       (30.0 + 30.0 * 0.10 + (30.0 * 0.21 + 30.0 * 0.10 * 0.21))::decimal
,       1
,       (case when b.booking_status != 'PASSED' then b.booking_status else 'PAID' end)::text::orderitemstatuses
,       case when b.booking_status = 'PAID' then 'tr_WDqYK6vllg' end
,       null
,       'Custom service'
from    "order" o
join    booking b on b.booking_id = o.order_id
order by random()
limit   ((select count(1) from "order") * current_setting('my.vars.factor_bespoke_order_item')::numeric)::int
on conflict do nothing;

--										      FEEDBACK (FROM WOMEN)
insert into feedback
	(avatar_url, user_name, user_company_name, user_company_position, user_role, feedback)
select
    null as avatar_url
,	(
        array[
            'Ava', 'Amelia', 'Evelyn', 'Abigail', 'Emma', 'Sophia', 'Aria', 'Isabella', 'Mia', 'Charlotte'
        ]
    )[floor(random() * 10) + 1] as user_name
,	(
        array[
            'Acme Corporation', 'Globex', 'Stark Industries', 'Umbrella Corporation', 'Wayne Enterprises',
            'Weyland-Yutani', null
        ]
    )[floor(random() * 7) + 1] as user_company_name
,	(
        array['CEO', 'Owner', 'Sales Manager', 'Manager', 'Event Manager', 'Designer', null]
    )[floor(random() * 6) + 1] as user_company_position
,	case when random() < 0.5 then 'BOOKER'::accountstates else 'VENDOR'::accountstates end as user_role
,	(
        array[
            'This service was a lifesaver for my last-minute event planning. I was able to find and book the perfect location within minutes. The process was easy and straightforward.'
        , 	'I was impressed with the variety of locations available on this service. I was able to find a unique and memorable space for my event that really made it stand out.'
        , 	'Booking through this service was a breeze. The staff were friendly and responsive to my needs, and the location was exactly what I was looking for.'
        , 	'I would definitely recommend this service to anyone looking to book a location for their event. The prices were reasonable and the booking process was easy.'
        , 	'I was blown away by the quality of service provided by this company. They went above and beyond to ensure that my event was a success.'
        , 	'The location I booked through this service was perfect for my business meeting. It had all the amenities we needed and was located in a convenient area.'
        , 	'I appreciated the flexibility this service offered in terms of booking times and dates. It made it easy to find a time that worked for all of my attendees.'
        , 	'The process of booking through this service was seamless from start to finish. I was able to find and book a great location with ease.'
        , 	'I was impressed with the range of locations available on this service. No matter what type of event I was planning, I was able to find a location that fit my needs.'
        , 	'The customer service provided by this company was outstanding. They were always available to answer my questions and help me find the perfect location.'
	    ]
    )[floor(random() * 10) + 1] as feedback
from generate_series(1, 10)
ON CONFLICT DO nothing;

--										      FEEDBACK (FROM MEN)
insert into feedback
	(avatar_url, user_name, user_company_name, user_company_position, user_role, feedback)
select
    null as avatar_url
,	(
        array[
            'Richard', 'Rene', 'Rick', 'Steven', 'Edwin', 'Bas', 'Virgil', 'Gerard', 'Dirk', 'Rob'
        ]
    )[floor(random() * 10) + 1] as user_name
,	(
        array[
            'Acme Corporation', 'Globex', 'Stark Industries', 'Umbrella Corporation', 'Wayne Enterprises',
            'Weyland-Yutani', null
        ]
    )[floor(random() * 7) + 1] as user_company_name
,	(
        array['CEO', 'Owner', 'Sales Manager', 'Manager', 'Event Manager', 'Designer', null]
    )[floor(random() * 6) + 1] as user_company_position
,	case when random() < 0.5 then 'BOOKER'::accountstates else 'VENDOR'::accountstates end as user_role
,	(
        array[
         	'The location I booked through this service exceeded my expectations. It was clean, well-maintained, and had all the amenities I needed for my event.'
        , 	'I appreciated the transparency of the booking process. The pricing was clear and upfront, and I did not encounter any hidden fees or surprises.'
        , 	'I was impressed with the level of detail provided about each location on this service. It made it easy to find a space that met all of my requirements.'
        , 	'I would definitely recommend this service to anyone in need of a location for their event. The quality of service and selection of locations are both top-notch'
        , 	'Booking through this service saved me a lot of time and stress. I was able to find and book a great location for my event without having to spend hours researching.'
        , 	'The staff were incredibly accommodating and easy to work with. They helped me find a location that fit my needs and made sure everything went smoothly on the day of my event.'
        , 	'I appreciated the ability to leave feedback about the location after my event. It is clear that this service values customer satisfaction and is always looking to improve.'
        , 	'The location I booked through this service was a hit with my attendees. I received multiple compliments on the space and how well it suited our event.'
        , 	'I was impressed with the range of amenities available at each location on this service. It made it easy to find a space that met all of my requirements.'
        , 	'Booking through this service was a breeze. I was able to find and book a great location in just a few clicks.'
	    ]
    )[floor(random() * 10) + 1] as feedback
from generate_series(1, 10)
ON CONFLICT DO nothing;

update  feedback f
set     avatar_url = (
            case when f.user_name in ('Ava', 'Amelia', 'Evelyn', 'Abigail', 'Emma', 'Sophia', 'Aria', 'Isabella', 'Mia', 'Charlotte')
            then (
                (   array[
                        -- examples of the avatars are located in the Imagekit examples folder
                        'https://media.asq.global/examples/feedback/female/image-lorem-face-3777__l1EaRAek9.jpg'
                    , 	'https://media.asq.global/examples/feedback/female/image-lorem-face-264_FAPn2aR-Or.jpg'
                    , 	'https://media.asq.global/examples/feedback/female/image-lorem-face-1948_5LjtreglC.jpg'
                    , 	'https://media.asq.global/examples/feedback/female/image-lorem-face-4184_Cl_j0XbdM.jpg'
                    , 	'https://media.asq.global/examples/feedback/female/image-lorem-face-6775_94zHcmWTc.jpg'
                    , 	'https://media.asq.global/examples/feedback/female/image-lorem-face-2688_ctq-cy3jg.jpg'
                    , 	'https://media.asq.global/examples/feedback/female/image-lorem-face-1512_pWcs-9NXpL.jpg'
                    , 	'https://media.asq.global/examples/feedback/female/image-lorem-face-5093_HEIHTOmCr.jpg'
                    , 	'https://media.asq.global/examples/feedback/female/image-lorem-face-2707_fK3UkKKJU.jpg'
                    , 	'https://media.asq.global/examples/feedback/female/image-lorem-face-823_mowf9KhNM.jpg'
                    ,   null
	                ]
                )[floor(random() * 11) + 1]
            ) else (
                (
                    array[
                        'https://media.asq.global/examples/feedback/male/image-lorem-face-4175_7V1wHott2.jpg'
                    , 	'https://media.asq.global/examples/feedback/male/image-lorem-face-6310_wNJ9C36A6.jpg'
                    , 	'https://media.asq.global/examples/feedback/male/image-lorem-face-2496_38pSnhRtt.jpg'
                    , 	'https://media.asq.global/examples/feedback/male/image-lorem-face-1507_Phx_-RkqmL.jpg'
                    , 	'https://media.asq.global/examples/feedback/male/image-lorem-face-466_CmVIKqLqE7.jpg'
                    , 	'https://media.asq.global/examples/feedback/male/image-lorem-face-587_KA86FnlSx.jpg'
                    , 	'https://media.asq.global/examples/feedback/male/image-lorem-face-2098_UhbM8oIcI0.jpg'
                    , 	'https://media.asq.global/examples/feedback/male/image-lorem-face-4849_PMbzbo5rO.jpg'
                    , 	'https://media.asq.global/examples/feedback/male/image-lorem-face-2409_6mMasqzx1.jpg'
                    , 	'https://media.asq.global/examples/feedback/male/image-lorem-face-985_k3qoc2I0i.jpg'
                    ,   null
                    ]
                )[floor(random() * 11) + 1]
            )
            end
        );

--                                                     SPACE TOP
insert into space_top(space_id, rank)
select  s.space_id
,       row_number() over (order by random()) - 1 as rank
from    "space" s
where   s.is_active is true
order by random()
limit   4;


-- Correct order finance

SET session_replication_role = 'replica'; -- else below query won't end for 40k bookings

-- temp table prep

create temp table if not exists t_order_item_agg_values
(
    order_id integer,
    service_fee numeric,
    vat numeric
);

CREATE INDEX t_order_item_agg_values_idx
  ON t_order_item_agg_values
  USING BTREE
  (order_id);

-- for: `o.order_subtotal is null or o.order_subtotal = 0.0`
CREATE INDEX order_total_idx
  ON  "order"
  USING BTREE
  (order_total);

insert into t_order_item_agg_values(order_id, service_fee, vat)
select      oi.order_id
,           sum(oi.service_fee)
,           sum(oi.vat)
from        order_item oi
group by    oi.order_id;

ANALYZE t_order_item_agg_values;

-- start updates to order table

-- set ts_offer_validity_dl only for order with related booking type 'OFFER'
update  "order" o
set     ts_offer_validity_dl = case when (b.booking_type = 'OFFER') then now() + interval '30 minutes' end
from    booking b
where   o.booking_id = b.booking_id;

-- update the order subtotal
update  "order" o
set     order_subtotal = _sub.order_subtotal
from    (
            select  sum(oi.order_item_price::decimal * oi.quantity)::decimal as order_subtotal
            ,       o.order_id
            from    "order" o
            join    order_item oi on oi.order_id=o.order_id
            where   o.order_subtotal is null or o.order_subtotal = 0.0
            group by o.order_id
        ) _sub
where   _sub.order_id = o.order_id;

-- Update order total
update  "order" o
set     service_fee = round(t.service_fee, 2)
,       service_fee_vat = round(t.service_fee * 0.21, 2)
,       service_fee_total = round(t.service_fee * 1.21, 2)
,       vat_total = round(t.vat, 2)
,       order_total_vat_excl = round(order_subtotal + t.service_fee, 2)
,       order_total = round(order_subtotal + t.service_fee + t.vat, 2)
,       total_paid = case when o.order_status in ('PAID', 'PASSED') then round(order_subtotal + t.service_fee + t.vat, 2) else o.total_paid end
,       payout_total = case when o.order_status in ('PAID', 'PASSED') then round((order_subtotal + t.service_fee + t.vat) / 1.1, 2) else o.total_paid end
from    t_order_item_agg_values t
where   o.order_total is null or o.order_total = 0.0
and     t.order_id = o.order_id;

--cleanup
drop index order_total_idx;
drop table t_order_item_agg_values;

-- ToDo: improve performance of favorite query below. For 40k spaces it runs 120 seconds.


--														FAVORITES
with _accounts_in_favorites_count as (
    select  (count(1) * current_setting('my.vars.factor_accounts_in_favorites')::numeric)::int
    from    account
),
_spaces_in_favorites_count as (
    select  (count(1) * current_setting('my.vars.factor_spaces_in_favorites')::numeric)::int
    from    "space"
),
_generated_account_ids as (
    select      ra as account_id
    ,           row_number() over (order by random()) as ix
    from        pg_temp.f_random_sample(
                    'account',
                    'account_id',
                    (select * from _accounts_in_favorites_count)
                ) as ra
	cross join  generate_series(1, current_setting('my.vars.max_repeat_accounts_in_favorites')::int) as gs
	order       by ix
),
_generated_space_ids as (
	select      rs as space_id
	,           row_number() over (order by random()) as ix
	from        pg_temp.f_random_sample(
                    'space',
                    'space_id',
                    (select * from _spaces_in_favorites_count)
                ) as rs
	cross join  generate_series(1, current_setting('my.vars.max_repeat_spaces_in_favorites')::int) as gs
	order       by ix
)
insert into rel_account_favorite_space(account_id, space_id)
select      account_id, space_id
from        _generated_account_ids as _gai
inner join  _generated_space_ids as _gsi on _gai.ix = _gsi.ix
on conflict do nothing;

--                                              VENDOR_PAYOUT
set session_replication_role = 'origin'; -- enable triggers

insert into vendor_payout(
    payment_id, payout_status, total_paid, total_payout, service_fee, iban_number, iban_name,
    organisation_id, finance_email, recipient_name, invoice_id, order_id
)
select  'some_id'
,       'PENDING'::payoutstatus
,       o.total_paid
,       o.payout_total
,       org.service_fee
,       ob.iban
,       ob.bank_ascription
,       org.organisation_id
,       org.finance_email
,       concat(a.first_name, ' ', a.last_name)
,       i.invoice_id
,       o.order_id
from    "order" o
join    booking b on o.booking_id = b.booking_id
join    organisation org on b.organisation_id = org.organisation_id
join    organisation_bank ob on org.organisation_id = ob.organisation_id
join    account_organisation_role aor on org.organisation_id = aor.organisation_id
join    account a on aor.account_id = a.account_id
join    invoice i on o.order_id = i.order_id
where   o.order_state = 'PAID'::orderstates
and     aor.role_id = 1 -- OWNER
order   by random()
limit   5
on conflict do nothing;

set session_replication_role = 'replica'; -- disable triggers

analyze vendor_payout;

--												REL_BOOKING_ACCOUNT
-- bookers
with settings (
    max_relation_records,
    max_account_id
) as (
    values (
        (select count(1) from booking)::int, -- max_relation_records
        (select count(1) from account)::int -- max_account_id
    )
)
insert into rel_booking_account(account_id, booking_id, relation_type)
select  gen.customer_id
,       b.booking_id
,       'booker'::bookingaccountrelationtypes
from    (
            select  pg_temp.f_random_number (1, s.max_account_id) as customer_id,
                    generate_series(1, s.max_relation_records) booking_id
            from    settings s
        ) gen, settings, booking b
where   b.booking_id = gen.booking_id
on conflict do nothing;

-- payers
insert into rel_booking_account(account_id, booking_id, relation_type)
select  a.account_id
,	    b.booking_id
,	    'payer'::bookingaccountrelationtypes
from    account a
,       booking b
where   a.account_id not in (select account_id from rel_booking_account)
and     b.booking_status = 'PAID'::bookingstatuses
and     b.booking_type != 'OFFER'::bookingtypes
order by random()
limit   50
on conflict do nothing;

analyze rel_booking_account;


--                                                          SEO Region
with _active_spaces_in_region as (
    select  count(1) as active_spaces
    ,       sr.seo_region_id
    ,       sr.seo_region_name ->> 'nl' as region_name_nl
    ,       sr.seo_region_name ->> 'en' as region_name_en
    from    "space" s
    left join    venue v on s.venue_id = v.venue_id
    left join    geo g on v.geo_id = g.geo_id
    left join    seo_city sc on g.seo_city_id = sc.seo_city_id
    left join    seo_region sr on sc.seo_region_id = sr.seo_region_id
    where   s.is_active is true
    group by sr.seo_region_id
)
update  seo_region sr
set     counter = _as.active_spaces
,       seo_region_description = jsonb_build_object(
            'nl', concat(
                'Welkom in '
            ,   _as.region_name_nl
            ,   '. In deze regio vind je veel ruimtes voor jouw evenement.'
            )
        ,   'en', concat(
                'Welcome to '
            ,   _as.region_name_en
            ,   '. In this region you can find many spaces for your event.'
            )
        )
from    _active_spaces_in_region _as
where   _as.seo_region_id = sr.seo_region_id;

analyze seo_region;


--                                                          SEO City
with _active_spaces_in_city as (
    select  count(1) as active_spaces
    ,       sc.seo_city_id
    ,       sc.seo_city_name ->> 'nl' as city_name_nl
    ,       sc.seo_city_name ->> 'en' as city_name_en
    from    "space" s
    left join    venue v on s.venue_id = v.venue_id
    left join    geo g on v.geo_id = g.geo_id
    left join    seo_city sc on g.seo_city_id = sc.seo_city_id
    where   s.is_active is true
    group by sc.seo_city_id
)
update  seo_city sc
set     counter = _ac.active_spaces
,       video_url = case
                        when sc.seo_city_name ->> 'nl' = 'Amsterdam'
                        then 'https://media.asq.global/gallery/city_video/Amsterdam_zwsAggc8N.mp4'
                        when sc.seo_city_name ->> 'nl' = 'Rotterdam'
                        then 'https://media.asq.global/gallery/city_video/Rotterdam_cfftdYSXm.mp4'
                    end
from    _active_spaces_in_city _ac
where   _ac.seo_city_id = sc.seo_city_id;

analyze seo_city;

update  geo g
set     seo_city_id = sc.seo_city_id
from    seo_city sc
where   concat('/', slugify(g.region), '/', slugify(g.city)) = sc.seo_city_slug;


-- 																	CLEANUP
-- delete bad generated order records
delete from "order"
where       order_total = 0
or          order_id not in (select order_id from order_item oi);

delete from "order" o
using       order_item oi
where       o.order_id = oi.order_id
and         oi.order_item_total is null;

-- delete bad generated bookings
delete from booking
where       booking_id not in (select booking_id from "order")
or          venue_id is null and space_id is null;

-- delete bad generated order item records
delete from order_item
where       order_item_type in ('SPACE', 'VENUE') and reference_id is null;

-- delete bad generated space_seo records
delete from space_seo
where       space_id not in (
                select  space_id
                from    "space"
            );

delete from space_seo_extra
where       space_id not in (
                select  space_id
                from    "space"
            );

delete from space_faq
where       space_id not in (
                select  space_id
                from    "space"
            );

-- 														CORRECT SESSION
SET session_replication_role = 'origin'; -- restore foreign key constraints.


-- with psql -x statement convert columns to rows and display in terminal.
select  (select count(*) from account) as account
,	    (select count(*) from account_organisation_role) as account_organisation_role
,	    (select count(*) from blacklist) as blacklist
,	    (select count(*) from booking) as booking
,	    (select count(*) from category) as category
,	    (select count(*) from category_label) as category_label
,	    (select count(*) from chat) as chat
,	    (select count(*) from city_faq) as city_faq
,	    (select count(*) from city_seo) as city_seo
,	    (select count(*) from city_seo_extra) as city_seo_extra
,	    (select count(*) from coc) as coc
,	    (select count(*) from collection) as collection
,	    (select count(*) from configuration) as configuration
,	    (select count(*) from configuration_label) as configuration_label
,	    (select count(*) from coupon) as coupon
,	    (select count(*) from "event") as "event"
,	    (select count(*) from event_notification) as event_notification
,	    (select count(*) from feature) as feature
,	    (select count(*) from feature_label) as feature_label
,	    (select count(*) from feedback) as feedback
,	    (select count(*) from geo) as geo
,	    (select count(*) from geo_place_json) as geo_place_json
,	    (select count(*) from image) as image
,	    (select count(*) from invoice) as invoice
,	    (select count(*) from "label") as "label"
,	    (select count(*) from "order") as "order"
,	    (select count(*) from order_item) as order_item
,	    (select count(*) from organisation) as organisation
,	    (select count(*) from organisation_bank) as organisation_bank
,	    (select count(*) from organisation_reliability_rating) as organisation_reliability_rating
,	    (select count(*) from rel_account_coupon) as rel_account_coupon
,	    (select count(*) from rel_account_event) as rel_account_event
,	    (select count(*) from rel_account_favorite_space) as rel_account_favorite_space
,	    (select count(*) from rel_booking_account) as rel_booking_account
,	    (select count(*) from rel_collection_social_media) as rel_collection_social_media
,	    (select count(*) from rel_organisation_collection) as rel_organisation_collection
,	    (select count(*) from rel_space_availability_calendar) as rel_space_availability_calendar
,	    (select count(*) from "role") as "role"
,	    (select count(*) from seo_city) as seo_city
,	    (select count(*) from seo_region) as seo_region
,	    (select count(*) from social_media) as social_media
,	    (select count(*) from social_media_label) as social_media_label
,	    (select count(*) from "space") as "space"
,	    (select count(*) from space_availability) as space_availability
,	    (select count(*) from space_calendar) as space_calendar
,	    (select count(*) from space_calendar_access) as space_calendar_access
,	    (select count(*) from space_category) as space_category
,	    (select count(*) from space_configuration) as space_configuration
,	    (select count(*) from space_faq) as space_faq
,	    (select count(*) from space_feature) as space_feature
,	    (select count(*) from space_seo) as space_seo
,	    (select count(*) from space_seo_extra) as space_seo_extra
,	    (select count(*) from space_top) as space_top
,	    (select count(*) from space_venue_service) as space_venue_service
,       (select count(*) from system_service) as system_service
,       (select count(*) from system_service_label) as system_service_label
,       (select count(*) from tag) as tag
,       (select count(*) from tag_translation) as tag_translation
,       (select count(*) from task_queue) as task_queue
,       (select count(*) from vendor_payout) as vendor_payout
,       (select count(*) from venue) as venue
,       (select count(*) from venue_feature) as venue_feature
,       (select count(*) from venue_service) as venue_service
,       (select count(*) from venue_tag) as venue_tag
,       (select count(*) from working_time) as working_time
;


-- Sources

--http://regilero.github.io/english/postgresql/2017/06/26/postgresql_advanced_generate_series/
--https://vnegrisolo.github.io/postgresql/generate-fake-data-using-sql
--https://stackoverflow.com/questions/18384159/define-table-and-column-names-as-arguments-in-a-plpgsql-function/18386034#18386034
--https://stackoverflow.com/questions/8674718/best-way-to-select-random-rows-postgresql
