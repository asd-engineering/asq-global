-- migrate:up
SET search_path TO asq,public;

-- label
create table label (
    label_id serial not null,
    label_name character varying(100) not null,
    description text,
    domain character varying(100), --domain is restricted
    scheme varchar(5),
    host varchar(20),
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint label_pkey primary key (label_id)
);

-- role
create table "role" (
    role_id serial not null,
    role_name character varying(100) not null,
    role_type roletype not null,
    constraint role_pkey primary key (role_id)
);

-- coc
create table coc (
    coc_id serial not null,
    coc varchar(8) not null,
    coc_json jsonb not null,
    last_check timestamp with time zone,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint coc_pkey primary key (coc_id)
);

create unique index ix_coc_coc on coc
using btree (coc);

-- seo_region table
create table seo_region (
    seo_region_id serial not null,
    seo_region_name jsonb default '{"nl": "", "en": ""}'::jsonb,
    seo_region_description jsonb default '{"nl": "", "en": ""}'::jsonb,
    seo_region_slug character varying not null unique,
    counter integer not null default 0,
    label_id integer,
    latitude float4,
    longitude float4,
    geom geometry(POINT, 4326),
    is_active boolean default false,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint seo_region_pkey primary key (seo_region_id),
    constraint seo_region_label_id_fkey foreign key (label_id) references label(label_id) on delete cascade
);
create index idx_seo_region_geom on seo_region
using gist (geom);

-- seo_city table
create table seo_city (
    seo_city_id serial not null,
    seo_region_id integer,
    seo_city_name jsonb default '{"nl": "", "en": ""}'::jsonb,
    seo_city_description jsonb default '{"nl": "", "en": ""}'::jsonb,
    seo_city_secondary_description_title jsonb default '{"nl": "", "en": ""}'::jsonb,
    seo_city_secondary_description jsonb default '{"nl": "", "en": ""}'::jsonb,
    seo_city_slug character varying not null unique,
    counter integer not null default 0,
    label_id integer,
    latitude float4,
    longitude float4,
    geom geometry(POINT, 4326),
    is_active boolean default false,
    video_url varchar(255) default null,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint seo_city_pkey primary key (seo_city_id),
    constraint seo_city_label_id_fkey foreign key (label_id) references label(label_id) on delete cascade,
    constraint seo_city_region_id_fkey foreign key (seo_region_id) references seo_region(seo_region_id) on delete cascade
);
create index idx_seo_city_geom on seo_city
using gist (geom);

-- geo
create table geo (
    geo_id serial not null,
    place_id varchar null,
    latitude numeric null,
    longitude numeric null,
    city varchar null,
    street varchar null,
    street_number varchar null,
    region varchar null,
    address varchar null,
    postal_code varchar null,
    geom geometry(POINT, 4326) null,
    country_code bpchar(2) NOT NULL,
    seo_city_id int4,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint geo_pkey primary key (geo_id),
    constraint geo_seo_city_id_fkey foreign key (seo_city_id) references seo_city(seo_city_id) on delete set null
);

create index idx_geo on geo
using gist (geom);

create unique index "ix_geo_place_id" on "geo"
using btree ("place_id");

-- geo_place_json
create table geo_place_json (
    geo_id integer not null,
    geo_place_json jsonb null,
    is_partial bool null,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint geo_place_json_pkey primary key (geo_id),
    constraint geo_place_json_geo_id_fkey foreign key (geo_id) references geo (geo_id) on delete cascade
);

-- account
create table account (
    account_id serial not null,
    email character varying(254),
    first_name character varying(50),
    last_name character varying(50),
    phone character varying(30),
    is_subscribed boolean not null,
    locale character varying(2) not null,
    social_networks json,
    email_verified boolean,
    phone_verified boolean,
    account_state accountstates,
    chat_token text,
    chat_user_id uuid unique not null default gen_random_uuid(),
    is_pending_update boolean,
    is_admin boolean not null default false,
    signup_source varchar,
    is_deleted boolean default false,
    ts_last_seen timestamp with time zone,
    event_permissions jsonb default '{}'::jsonb,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint account_pkey primary key (account_id)
);

create unique index ix_account_email on account
using btree (email);

create unique index ix_account_phone on account
using btree (phone);

-- organisation
create table organisation (
    organisation_id serial not null,
    organisation_type organisationtypes not null,
    organisation_name character varying(100),
    coc varchar(8),
    coc_geo_id integer,
    vat_number character varying(14),
    vat_rate integer,
    is_finance_coc_geo boolean,
    finance_geo_id integer,
    finance_email character varying(254),
    service_fee smallint default 10 not null,
    is_update_allowed boolean not null default true,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint organisation_pkey primary key (organisation_id),
    constraint organisation_coc_geo_id_fkey foreign key (coc_geo_id) references geo (geo_id),
    constraint organisation_finance_geo_id_fkey foreign key (finance_geo_id) references geo (geo_id)
);

-- organisation_bank
create table organisation_bank (
    organisation_bank_id serial not null,
    organisation_id integer not null,
    bank_ascription character varying(100),
    iban character varying(34),
    account_type character varying(100),
    is_joined_account boolean,
    country_name character varying(100),
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    is_active boolean,
    bluem_info xml,
    constraint organisation_bank_pkey primary key (organisation_bank_id),
    constraint organisation_bank_organisation_id_fkey foreign key (organisation_id) references organisation (organisation_id)
);

-- account_organisation_role
create table account_organisation_role (
    account_id integer not null,
    organisation_id integer not null,
    role_id integer not null,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint account_organisation_role_pkey primary key (account_id, organisation_id, role_id),
    constraint account_organisation_role_account_id_fkey foreign key (account_id) references account (account_id),
    constraint account_organisation_role_organisation_id_fkey foreign key (organisation_id) references organisation (organisation_id),
    constraint account_organisation_role_role_id_fkey foreign key (role_id) references role (role_id)
);

create unique index idx_account_organisation_role_account_id_role_id on account_organisation_role (account_id, role_id);

-- category
create table category (
    category_id serial not null,
    category_name character varying(100) not null,
    category_description text,
    category_json json,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint category_pkey primary key (category_id)
);

-- category_label
create table category_label (
    category_id integer not null,
    label_id integer not null,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint category_label_pkey primary key (category_id, label_id),
    constraint category_label_category_id_fkey foreign key (category_id) references category (category_id),
    constraint category_label_label_id_fkey foreign key (label_id) references label (label_id)
);

-- feature
create table feature (
    feature_id serial not null,
    feature_type featuretypes not null,
    feature_name character varying(40) not null,
    description text,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint feature_pkey primary key (feature_id)
);

-- feature_label
create table feature_label (
    feature_id integer not null,
    label_id integer not null,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint feature_label_pkey primary key (feature_id, label_id),
    constraint feature_label_feature_id_fkey foreign key (feature_id) references feature (feature_id),
    constraint feature_label_label_id_fkey foreign key (label_id) references label (label_id)
);

-- configuration
create table configuration (
    configuration_id serial not null,
    configuration_type configurationtypes not null, -- change to name
    icon_name varchar(20) null,
    ts_created timestamptz null default (now() at time zone 'utc'),
    ts_updated timestamptz null,
    constraint configuration_pkey primary key (configuration_id)
);

-- configuration_label
create table configuration_label (
    configuration_id integer not null,
    label_id integer not null,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint configuration_label_pkey primary key (configuration_id, label_id),
    constraint configuration_label_configuration_id_fkey foreign key (configuration_id) references configuration (configuration_id),
    constraint configuration_label_label_id_fkey foreign key (label_id) references label (label_id)
);

-- system_service
create table system_service (
    system_service_id serial not null,
    system_service_name character varying(40) not null,
    description text null,
    system_service_type systemservicetypes,
    is_vendor_manageable boolean not null default true,
    allow_on_demand boolean,
    is_always_on_demand boolean,
    is_inventory_allowed boolean,
    expect_quantity boolean,
    order_type orderitemtypes,
    is_space boolean,
    is_venue boolean,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint system_service_pkey primary key (system_service_id)
);

-- system_service_label
create table system_service_label (
    system_service_id integer not null,
    label_id integer not null,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint system_service_label_pkey primary key (system_service_id, label_id),
    constraint system_service_label_label_id_fkey foreign key (label_id) references label (label_id),
    constraint system_service_label_system_service_id_fkey foreign key (system_service_id) references system_service (system_service_id)
);

-- venue
create table venue (
    venue_id serial not null,
    venue_name character varying(100) not null,
    venue_description character varying(3000),
    geo_id integer,
    organisation_id integer not null,
    allow_customer_catering boolean,
    contact_name character varying(40) not null,
    contact_phone character varying(20),
    contact_email character varying(254) not null,
    venue_hash character varying(8) not null,
    venue_slug text not null,
    venue_url text not null,
    venue_type venuetype,
    venue_meta_title varchar(100),
    venue_meta_description varchar(200),
    venue_rules character varying(3000),
    is_deleted boolean not null default false,
    is_active boolean not null default false,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint venue_pkey primary key (venue_id),
    constraint venue_geo_id_fkey foreign key (geo_id) references geo (geo_id) on delete set null,
    constraint venue_organisation_id_fkey foreign key (organisation_id) references organisation (organisation_id)
);

create unique index "idx_venue_venue_hash" on "venue" ("venue_hash");
CREATE INDEX venue_geo_id_idx ON venue USING btree (geo_id);

-- working_time
create table working_time (
    working_time_id serial not null,
    venue_id integer not null,
    week_day integer not null,
    open_time integer not null, -- in minutes starting from the midnight, ex. 9:30 a.m. is 9*60+30=570 minutes
    close_time integer not null,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint working_time_pkey primary key (working_time_id),
    constraint working_time_venue_id_fkey foreign key (venue_id) references venue (venue_id) on delete cascade,
    unique (venue_id, week_day)
);

-- venue_feature
create table venue_feature (
    venue_id integer not null,
    feature_id integer not null,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint venue_feature_pkey primary key (venue_id, feature_id),
    constraint venue_feature_feature_id_fkey foreign key (feature_id) references feature (feature_id) on delete cascade,
    constraint venue_feature_venue_id_fkey foreign key (venue_id) references venue (venue_id) on delete cascade
);

create unique index "idx_venue_feature_venue_id_feature_id" on "venue_feature" ("venue_id", "feature_id");

-- venue_service
create table venue_service (
    venue_service_id serial not null,
    venue_id integer not null,
    system_service_id integer not null,
    price double precision not null,
    vat_rate integer not null,
    description text,
    is_inventory_enabled boolean,
    is_on_demand boolean,
    is_enabled boolean,
    max_inventory smallint,
    venue_service_order_type orderitemtypes not null,
    is_mandatory boolean default false,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint venue_service_pkey primary key (venue_service_id),
    constraint venue_service_system_service_id_fkey foreign key (system_service_id) references system_service (system_service_id) on delete cascade,
    constraint venue_service_venue_id_fkey foreign key (venue_id) references venue (venue_id) on delete cascade
);

create unique index "idx_venue_service_venue_id_system_service_id" on "venue_service" ("venue_id", "system_service_id");

-- space
create table space (
    space_id serial not null,
    venue_id integer not null,
    space_name character varying(100),
    internal_name character varying(100) not null,
    space_description text,
    space_reference character varying(100),
    access_instructions text,
    booking_limit smallint not null,
    space_size smallint,
    has_discount boolean,
    discount_percentage smallint,
    discount_description text,
    wifi_name character varying(40),
    wifi_code character varying(40),
    min_guests int4,
    max_guests int4,
    space_booking_type spacebookingtypes,
    cancellation_th integer,
    book_before_min_th integer,
    book_before_max_th integer,
    host_approval_th integer,
    short_day_price double precision,
    half_day_price double precision,
    day_price double precision,
    full_day_price double precision,
    preparation_time integer,
    service_break integer,
    space_url text not null,
    space_meta_title varchar(100),
    space_meta_description varchar(200),
    is_afterpay_allowed boolean not null default false,
    is_payment_options_selectable boolean default true,
    is_prospect boolean default false,
    is_deleted boolean not null default false,
    is_active boolean not null default false,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint space_pkey primary key (space_id),
    constraint space_venue_id_fkey foreign key (venue_id) references venue (venue_id) on delete cascade
);

CREATE INDEX space_venue_id_idx ON space USING btree (venue_id);

-- space_category
create table space_category (
    space_id integer not null,
    category_id integer not null,
    has_mandatory boolean,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint space_category_pkey primary key (space_id, category_id),
    constraint space_category_category_id_fkey foreign key (category_id) references category (category_id) on delete cascade,
    constraint space_category_space_id_fkey foreign key (space_id) references space (space_id) on delete cascade deferrable initially deferred -- postpone FK existence check to the end of transaction (for graphql)
);

-- space_configuration
create table space_configuration (
    space_id integer not null,
    configuration_id integer not null,
    is_default boolean,
    configuration_price double precision not null,
    min_guests integer,
    max_guests integer,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint space_configuration_pkey primary key (space_id, configuration_id),
    constraint space_configuration_configuration_id_fkey foreign key (configuration_id) references configuration (configuration_id) on delete cascade,
    constraint space_configuration_space_id_fkey foreign key (space_id) references space (space_id) on delete cascade deferrable initially deferred -- postpone FK existence check to the end of transaction (for graphql)
);

-- space_feature
create table space_feature (
    space_id integer not null,
    feature_id integer not null,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint space_feature_pkey primary key (space_id, feature_id),
    constraint space_feature_feature_id_fkey foreign key (feature_id) references feature (feature_id) on delete cascade,
    constraint space_feature_space_id_fkey foreign key (space_id) references space (space_id) on delete cascade deferrable initially deferred -- postpone FK existence check to the end of transaction (for graphql)
);

-- space_venue_service
create table space_venue_service (
    space_id integer not null,
    venue_service_id integer not null,
    label_id integer,
    is_present_in_space boolean not null default true,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint space_venue_service_pkey primary key (space_id, venue_service_id),
    constraint space_venue_service_label_id_fkey foreign key (label_id) references label (label_id) on delete cascade,
    constraint space_venue_service_space_id_fkey foreign key (space_id) references space (space_id) on delete cascade deferrable initially deferred, -- postpone FK existence check to the end of transaction (for graphql),
    constraint space_venue_service_venue_service_id_fkey foreign key (venue_service_id) references venue_service (venue_service_id) on delete cascade
);

-- space_calendar_access
-- sequence gaps are possible due to upserts on conflict
create table space_calendar_access (
    space_calendar_access_id serial not null,
    account_id integer not null,
    space_id integer not null,
    profile_id varchar not null,
    access_token varchar default null,
    refresh_token varchar default null,
    token_expiration timestamptz default null,
    provider_name varchar not null,
    provider_service varchar not null,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint space_calendar_access_pkey primary key (space_calendar_access_id),
    constraint space_calendar_access_account_id_fkey foreign key (account_id) references account(account_id) on delete cascade,
    constraint space_calendar_access_space_id_fkey foreign key (space_id) references "space"(space_id) on delete cascade
);
create unique index idx_space_calendar_access_account_id_space_id on space_calendar_access (account_id, space_id);

-- space_calendar
-- sequence gaps are possible due to upserts on conflict
create table space_calendar (
    space_calendar_id serial not null,
    space_id integer not null,
    calendar_id varchar not null unique,
    space_calendar_access_id int not null,
    calendar_name varchar not null,
    is_deleted boolean not null default false,
    is_synchronized boolean not null default false,
    is_new boolean not null default false,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint space_calendar_pkey primary key (space_calendar_id),
    constraint space_calendar_space_id_fkey foreign key (space_id) references "space"(space_id) on delete cascade,
    constraint space_calendar_space_calendar_access_id_fkey foreign key (space_calendar_access_id)
        references space_calendar_access(space_calendar_access_id) on delete cascade
);
create unique index idx_space_calendar_space_id_calendar_id_profile_id
    on space_calendar (space_id, calendar_id, space_calendar_access_id);

-- space_availability
create table space_availability (
    space_availability_id serial not null,
    space_id integer not null,
    slot_from timestamp with time zone not null,
    slot_to timestamp with time zone not null,
    is_opened boolean not null,
    calendar_event_uid varchar(255),
    calendar_id varchar,
    slot_name varchar(255),
    slot_description varchar,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint space_availability_pkey primary key (space_id, slot_from, slot_to),
    constraint space_availability_space_id_fkey foreign key (space_id) references "space" (space_id) on delete cascade,
    constraint space_availability_calendar_id_fkey foreign key (calendar_id) references space_calendar (calendar_id) on delete set null
);
alter table space_availability add constraint space_availability_id_idx unique (space_availability_id);

-- image
create table image (
    image_id serial not null,
    label_id integer,
    entity_id integer,
    entity_type imageentitytypes,
    "order" integer,
    image_meta jsonb null,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint image_pkey primary key (image_id),
    constraint image_label_id_fkey foreign key (label_id) references label (label_id)
);

CREATE INDEX image_entity_id_idx ON image USING btree (entity_id, label_id, entity_type);

-- booking
create table booking (
    booking_id serial not null,
    booking_hash character varying(8),
    venue_id integer,
    space_id integer,
    organisation_id integer not null,
    booking_start timestamp with time zone,
    booking_end timestamp with time zone,
    preparation_time integer,
    cleaning_time integer,
    week_number integer,
    day_number integer,
    slot_start timestamp with time zone,
    slot_end timestamp with time zone,
    attendees integer,
    reservation_time integer,
    order_cancellation_time integer,
    ts_reservation_end timestamp with time zone,
    is_reservation_extended boolean default false,
    is_on_dispute boolean default false,
    is_discount_applied boolean default false,
    offer_validity_time integer,
    meeting_name varchar,
    cancellation_reason varchar,
    meeting_description text,
    booking_status bookingstatuses,
    booking_type bookingtypes,
    is_visible boolean default true,
    is_deleted boolean default false,
    booking_meta json,
    is_afterpay_requested boolean not null default false,
    origin_id int4,
    is_on_change_mode boolean default false,
    can_be_edited boolean default true,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint booking_pkey primary key (booking_id),
    constraint booking_venue_id_fkey foreign key (venue_id) references venue (venue_id) on delete set null,
    constraint booking_space_id_fkey foreign key (space_id) references space (space_id) on delete set null,
    constraint booking_organisation_id_fkey foreign key (organisation_id) references organisation (organisation_id) on delete set null,
    constraint booking_origin_id_fkey foreign key (origin_id) references booking(booking_id) on delete set null
);

CREATE INDEX booking_space_id_idx ON booking USING btree (space_id);
CREATE INDEX booking_venue_id_idx ON booking USING btree (venue_id);
CREATE INDEX booking_organisation_id_idx ON booking USING btree (organisation_id);

-- order
create table "order"(
    order_id serial not null,
    booking_id integer,
    order_status orderstatuses,
    order_subtotal numeric not null, -- host will earn
    service_fee numeric not null,
    vat_total numeric not null,
    discount_total numeric not null default 0,
    order_total_vat_excl numeric not null,
    order_total numeric not null, -- customer will pay
    total_paid numeric not null default 0.0,
    refunded_total numeric not null,
    ts_host_approval_dl timestamp with time zone,
    ts_host_approval_action timestamp with time zone,
    ts_customer_approval_dl timestamp with time zone,
    ts_order_cancellation_dl timestamp with time zone,
    ts_host_decline_action timestamp with time zone,
    order_dispute_th integer not null,
    ts_order_dispute_dl timestamp with time zone,
    ts_offer_validity_dl timestamp with time zone,
    payment_link varchar,
    ts_payment_expiration_dl timestamp with time zone,
    order_state orderstates,
    order_meta jsonb,
    payout_total numeric,
    service_fee_vat numeric,
    service_fee_total numeric,
    is_deleted boolean default false,
    is_on_change_mode boolean default false,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint order_pkey primary key (order_id),
    constraint order_booking_id_fkey foreign key (booking_id) references booking (booking_id) on delete set null
);


-- order_item
create table order_item (
    order_item_id serial not null,
    order_id integer,
    booking_id integer,
    reference_id integer,
    order_item_type bookingorderitemtypes,
    payment_id text,
    refund_id text,
    replacement_id integer,
    order_item_price numeric not null,
    service_fee_rate integer not null,
    service_fee numeric not null,
    vat_rate integer not null,
    vat numeric not null,
    order_item_total numeric not null,
    discount numeric not null default 0,
    discount_rate integer,
    discount_applied boolean not null default false,
    quantity integer,
    order_item_status orderitemstatuses,
    order_item_name text,
    order_item_description text,
    is_deleted boolean default false,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint order_item_pkey primary key (order_item_id),
    constraint order_item_order_id_fkey foreign key (order_id) references "order" (order_id) on delete set null,
    constraint order_item_booking_id_fkey foreign key (booking_id) references booking (booking_id) on delete set null,
    constraint order_item_replacement_id_fkey foreign key (replacement_id) references order_item (order_item_id) on delete set null
);

-- event
create table event (
    event_id serial not null,
    event_name eventnames,
    event_type eventtypes,
    email boolean,
    sms boolean,
    internal boolean,
    is_vendor boolean not null default false,
    is_booker boolean not null default false,
    is_editable boolean not null default false,
    event_scope eventscopes not null default 'BOOKING',
    constraint event_pkey primary key (event_id)
);

-- event_notification
create table event_notification (
    event_notification_id serial not null,
    account_id integer not null,
    venue_id integer,
    space_id integer,
    organisation_id integer,
    booking_id integer,
    event_name eventnames,
    event_type eventtypes not null,
    event_status eventstatuses not null,
    is_read boolean not null default false,
    is_deleted boolean not null default false,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint event_notification_pkey primary key (event_notification_id),
    constraint event_notification_account_id_fkey foreign key (account_id) references "account" (account_id) on delete cascade,
    constraint event_notification_venue_id_fkey foreign key (venue_id) references "venue" (venue_id) on delete cascade,
    constraint event_notification_space_id_fkey foreign key (space_id) references "space" (space_id) on delete cascade,
    constraint event_notification_organisation_id_fkey foreign key (organisation_id) references "organisation" (organisation_id) on delete cascade,
    constraint event_notification_booking_id_fkey foreign key (booking_id) references "booking" (booking_id) on delete cascade
);
CREATE UNIQUE INDEX event_notification_venue_id_event_name_idx ON event_notification (venue_id, event_name)
WHERE event_name = 'day_overview'::eventnames;

-- rel_account_favorite_space
create table rel_account_favorite_space (
    account_id integer not null,
    space_id integer not null,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint favorite_space_pkey primary key (account_id, space_id),
    constraint favorite_space_account_id_fkey foreign key (account_id) references account (account_id) on delete cascade,
    constraint favorite_space_space_id_fkey foreign key (space_id) references "space" (space_id) on delete cascade
);

-- chat
create table chat (
    chat_id serial not null,
    chat_user_id uuid,
    chat_type chattypes not null,
    channel_id varchar not null,
    organisation_id integer,
    account_id integer not null,
    entity_id integer,
    is_deleted boolean default false,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint chat_pkey primary key (chat_id),
    constraint chat_customer_id_fkey foreign key (account_id) references account (account_id) on delete set null,
    constraint chat_user_id_pkey foreign key (chat_user_id) references account (chat_user_id) on delete set null
);
create index chat_channel_id_idx ON chat USING btree (channel_id);
create unique index idx_chat_organisation_customer_entity on chat (organisation_id, account_id, entity_id, chat_type);

-- payout_result_audit
create table payout_result_audit (
    payout_result_audit_id serial not null,
    payout_result_id int not null,
    recipients varchar[],
    is_sent boolean default false,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint payout_result_audit_pkey primary key (payout_result_audit_id)
);

-- task_queue queue
create table task_queue (
    task_id serial not null,
    event_name character varying(300) not null,
    payload jsonb not null,
    is_delivered boolean not null default false,
    message_id varchar,
    is_bounced boolean not null default false,
    is_opened boolean not null default false,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone
);

alter table if exists payout alter column invoice_id type varchar using invoice_id::text;

-- invoice
create table invoice (
    invoice_year smallint not null,
    invoice_month smallint not null,
    invoice_number int not null,
    invoice_id varchar not null unique,
    invoice_type invoicetypes not null,
    order_id integer,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    primary key (invoice_year, invoice_month, invoice_number),
    constraint invoice_order_id_fkey foreign key (order_id) references "order" (order_id) on delete cascade
);
create unique index "idx_invoice_invoice_id" on invoice("invoice_id");

-- rel_booking_account
create table rel_booking_account (
    rel_booking_account_id serial not null,
    account_id integer,
    booking_id integer not null,
    relation_type bookingaccountrelationtypes,
    organisation character varying(300),
    address text,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint rel_booking_account_pkey primary key (rel_booking_account_id),
    constraint rel_booking_account_booking_id_fkey foreign key (booking_id) references booking (booking_id) on delete cascade,
    constraint rel_booking_account_account_id_fkey foreign key (account_id) references account (account_id) on delete cascade
);

-- rel_space_availability_calendar
-- the table is used to keep references to the space availability records
-- which were created after the synchronization to the specific existing external user calendar
-- this information is then used to rollback synchronization changes when the vendor unsubscribes from the calendar
-- with rollback option enabled.
-- This helper through table helps to identify availability slots pending for rollback.
create table rel_space_availability_calendar (
    space_availability_id integer not null,
    calendar_id varchar not null,
    ts_created timestamp with time zone default (now() at time zone 'utc'),
    ts_updated timestamp with time zone,
    constraint rel_space_availability_calendar_pkey primary key (space_availability_id, calendar_id),
    constraint rel_space_availability_calendar_space_availability_id_fkey foreign key (space_availability_id)
        references space_availability(space_availability_id) on delete cascade,
    constraint rel_space_availability_calendar_calendar_id_fkey foreign key (calendar_id)
        references space_calendar(calendar_id) on delete cascade
);

-- collection
create table collection (
    collection_id serial not null,
    collection_name character varying(100),
    slug character varying not null unique,
    collection_hash character varying(8) not null unique,
    promo_text jsonb default '{"nl": "", "en": ""}'::jsonb,
    about_us jsonb default '{"nl": "", "en": ""}'::jsonb,
    website varchar null,
    has_public_page boolean default false,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint collection_pkey primary key (collection_id)
);
create unique index "idx_collection_slug" on collection(slug);
create unique index "idx_collection_hash" on collection(collection_hash);

-- rel_organisation_collection
create table rel_organisation_collection (
    organisation_id integer not null,
    collection_id integer not null,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint rel_organisation_collection_pkey primary key (organisation_id, collection_id),
    constraint rel_organisation_collection_organisation_id_fkey foreign key (organisation_id) references organisation (organisation_id),
    constraint rel_organisation_collection_collection_id_fkey foreign key (collection_id) references collection (collection_id)
);

-- social_media
create table if not exists social_media (
    social_media_id serial not null,
    social_media_name character varying(100) not null,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint social_media_pkey primary key (social_media_id)
);
create unique index idx_social_media_name on social_media(social_media_name);

-- social_media_label
create table if not exists social_media_label (
    social_media_id integer not null,
    label_id integer not null,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint social_media_label_pkey primary key (social_media_id, label_id),
    constraint social_media_label_social_media_id_fkey foreign key (social_media_id) references social_media (social_media_id) on delete cascade,
    constraint social_media_label_label_id_fkey foreign key (label_id) references label (label_id) on delete cascade
);

-- rel_collection_social_media
create table if not exists rel_collection_social_media (
    collection_id integer not null,
    social_media_id integer not null,
    social_media_link varchar null,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint rel_collection_social_media_pkey primary key (collection_id, social_media_id),
    constraint rel_collection_social_media_collection_id_fkey foreign key (collection_id) references collection (collection_id) on delete cascade,
    constraint rel_collection_social_media_social_media_id_fkey foreign key (social_media_id) references social_media (social_media_id) on delete cascade
);

-- coupon
create table if not exists coupon (
    coupon_id serial not null,
    venue_id integer, -- when set, the discount will apply to all spaces of this venue
    space_id integer, -- when set, the discount will apply only to the given space
    coupon_code character varying(50) not null,
    coupon_description character varying(500),
    starts_from timestamp with time zone not null, -- timestamp a coupon is valid from
    expires_at timestamp with time zone, -- timestamp a coupon is valid to (optional)
    discount_percentage smallint not null, -- coupon discount rate
    usage_limit smallint not null default 1, -- the number of times a coupon can be successfully used
    times_applied smallint not null default 0, -- the number of times a coupon is successfully applied (pending for booking)
    times_used smallint not null default 0, -- the number of times a coupon is successfully used (something is booked)
    is_active boolean not null default false, -- coupons are created inactive by default, need user action to activate
    is_multi_use boolean not null default false, -- when set, a coupon can be used multiple times by the same user
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint coupon_pkey primary key (coupon_id),
    constraint coupon_venue_id_fkey foreign key (venue_id) references venue (venue_id) on delete cascade,
    constraint coupon_space_id_fkey foreign key (space_id) references "space" (space_id) on delete cascade
);

-- rel_account_coupon
create table rel_account_coupon (
    rel_account_coupon_id serial not null,
    account_id integer not null,
    coupon_id integer not null,
    is_used boolean not null default false,
    times_used int not null default 0,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint rel_account_coupon_id_pkey primary key(rel_account_coupon_id),
    constraint rel_account_coupon_account_id_fkey foreign key (account_id) references account (account_id) on delete cascade,
    constraint rel_account_coupon_coupon_id_fkey foreign key (coupon_id) references coupon (coupon_id) on delete cascade
);

-- tag
create table tag (
    tag_id serial not null,
    importance integer not null,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint tag_pkey primary key (tag_id)
);

create table tag_translation (
    tag_translation_id serial not null,
    tag_id integer not null,
    nl text not null unique,
    en text not null unique,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint tag_translation_pkey primary key (tag_translation_id),
    constraint tag_translation_tag_id_fkey foreign key (tag_id) references tag (tag_id) on delete cascade
);

-- venue_tag
create table venue_tag (
    venue_id integer not null,
    tag_id integer not null,
    is_active boolean not null default false,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint venue_tag_pkey primary key (venue_id, tag_id),
    constraint venue_tag_tag_id_fkey foreign key (tag_id) references tag (tag_id) on delete cascade,
    constraint venue_tag_venue_id_fkey foreign key (venue_id) references venue (venue_id) on delete cascade
);

-- feedback
create table if not exists feedback (
    feedback_id serial not null,
    account_id int4,
    avatar_url varchar,
    avatar_image_id varchar,
    user_name varchar not null,
    user_company_name varchar,
    user_company_position varchar,
    user_role accountstates not null,
    feedback text,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint feedback_pkey primary key(feedback_id)
);

-- space_top
create table if not exists space_top (
    top_id serial not null,
    space_id integer not null,
    rank integer not null,
    ts_created timestamp not null default now(),
    constraint space_top_pkey primary key(top_id),
    constraint space_top_space_id_fkey foreign key (space_id) references space(space_id) on delete cascade
);

-- organisation_reliability_rating
create table if not exists organisation_reliability_rating (
    rating_id serial not null,
    organisation_id integer not null,
    score integer check (score >= 0 and score <= 10),
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint organisation_reliability_rating_pkey primary key (rating_id),
    constraint organisation_reliability_rating_organisation_id_fkey foreign key (organisation_id) references organisation (organisation_id) on delete cascade
);

-- blacklist
create table blacklist (
    blacklist_id serial not null,
    ip_address character varying(50),
    email character varying(100),
    description text,
    ts_created timestamp with time zone default (now()),
    constraint blacklist_pkey primary key (blacklist_id)
);

-- rel_account_event
create table rel_account_event (
    account_id integer not null,
    event_id integer not null,
    is_enabled boolean not null default true,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    constraint rel_account_event_pkey primary key (account_id, event_id),
    constraint rel_account_event_account_id_fkey foreign key (account_id) references account (account_id) on delete cascade,
    constraint rel_account_event_event_id_fkey foreign key (event_id) references "event" (event_id) on delete cascade
);

-- migrate:down

drop table if exists blacklist;

drop table if exists organisation_reliability_rating;

drop table if exists space_top;

drop table if exists feedback;

drop table if exists venue_tag;

drop table if exists tag_translation;

drop table if exists tag;

drop table if exists rel_account_coupon;

drop table if exists coupon;

drop table  if exists rel_collection_social_media;

drop table social_media_label;

drop table social_media cascade;

drop table if exists rel_organisation_collection;

drop table if exists collection;

drop table rel_space_availability_calendar;

drop table space_calendar;

drop table space_calendar_access;

drop table rel_booking_account cascade;

drop table invoice cascade;

alter table if exists payout alter column invoice_id type int4 using nullif(regexp_replace(invoice_id , '\D','','g'), '')::int4;

drop table account cascade;

drop table coc cascade;

drop table geo cascade;

drop table seo_region cascade;

drop table seo_city cascade;

drop table role cascade;

drop table geo_place_json cascade;

drop table organisation cascade;

drop table account_organisation_role cascade;

drop table label cascade;

drop table category cascade;

drop table category_label cascade;

drop table feature cascade;

drop table feature_label cascade;

drop table configuration cascade;

drop table configuration_label cascade;

drop table system_service cascade;

drop table system_service_label cascade;

drop table venue cascade;

drop table venue_feature cascade;

drop table venue_label cascade;

drop table venue_service cascade;

drop table space cascade;

drop table space_category cascade;

drop table space_configuration cascade;

drop table space_feature cascade;

drop table space_venue_service cascade;

drop table image cascade;

drop table "order" cascade;

drop table order_item cascade;

drop table booking cascade;

drop table event cascade;

drop table event_notification cascade;

drop table favorite_space cascade;

drop table organisation_bank cascade;

drop table working_time cascade;

drop table space_availability cascade;

drop table payout_result_audit cascade;

drop table task_queue cascade;
