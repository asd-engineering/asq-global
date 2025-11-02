-- migrate:up
SET search_path TO asq;

-- accountstates
-- DROP TYPE IF EXISTS accountstates;
create type accountstates as ENUM (
    'VENDOR',
    'BOOKER'
);

-- spacebookingtypes
-- DROP TYPE IF EXISTS spacebookingtypes;
create type spacebookingtypes as ENUM (
    'DIRECT',
    'MANUAL'
);

-- configurationtypes
-- DROP TYPE IF EXISTS configurationtypes;
create type configurationtypes as ENUM (
    'BLOCK',
    'U_SHAPE',
    'THEATRE',
    'CLASSROOM',
    'CIRCLE',
    'OPEN_SPACE',
    'COCKTAIL',
    'INFORMAL',
    'BANQUET'
);

-- featuretypes
-- DROP TYPE IF EXISTS featuretypes;
create type featuretypes as ENUM (
    'GLOBAL',
    'SPACE',
    'VENUE'
);

-- imageentitytypes
-- DROP TYPE IF EXISTS imageentitytypes;
create type imageentitytypes as ENUM (
    'ACCOUNT',
    'ORGANISATION',
    'SPACE',
    'VENUE'
);

-- orderitemtypes
-- DROP TYPE IF EXISTS orderitemtypes;
create type orderitemtypes as enum (
    'ARRANGEMENT',
    'PER_HOUR',
    'PER_ITEM',
    'PER_ITEM_OR_PER_HOUR',
    'PER_PERSON',
    'STATIC'
);

-- organisationtypes
-- DROP TYPE IF EXISTS organisationtypes;
create type organisationtypes as ENUM (
    'PRIVATE',
    'PUBLIC'
);

-- roletype
-- DROP TYPE IF EXISTS roletype;
create type roletype as ENUM (
    'CLEANER',
    'FINANCE',
    'KEY_MANAGER',
    'OWNER',
    'SUPPORT',
    'VENUE_MANAGER'
);

-- systemservicetypes
-- DROP TYPE IF EXISTS systemservicetypes;
create type systemservicetypes as ENUM (
    'CATERING',
    'FACILITY',
    'HUMAN_RESOURCE'
);

-- orderstatuses
-- DROP TYPE IF EXISTS orderstatuses;
create type orderstatuses as ENUM (
    'CANCELLED',
    'DECLINED',
    'DRAFT',
    'EXPIRED',
    'PAID',
    'PASSED',  -- deprecated
    'PAYMENT_PROCESSING',
    'PENDING',
    'REFUNDED'
);

-- bookingorderitemtypes
-- DROP TYPE IF EXISTS bookingorderitemtypes;
create type bookingorderitemtypes as ENUM (
    'CONFIGURATION',
    'CUSTOM',
    'SERVICE',
    'SPACE',
    'VENUE'
);

-- orderitemstatuses
-- DROP TYPE IF EXISTS orderitemstatuses;
create type orderitemstatuses as ENUM (
    'CANCELLED',
    'DECLINED',
    'DRAFT',
    'EXPIRED',
    'PAID',
    'PAYMENT_PROCESSING',
    'PENDING',
    'REFUNDED'
);

-- bookingstatuses
-- DROP TYPE IF EXISTS bookingstatuses;
create type bookingstatuses as ENUM (
    'CANCELLED',
    'DECLINED',
    'DRAFT',
    'EXPIRED',
    'PAID',
    'PASSED',
    'PAYMENT_PROCESSING',
    'PENDING'
);

-- bookingtypes
-- DROP TYPE IF EXISTS bookingtypes;
create type bookingtypes as ENUM (
    'DIRECT',
    'OFFER',
    'REQUEST'
);

-- orderstates
-- DROP TYPE IF EXISTS orderstates;
create type orderstates as enum (
    'CLOSED_BY_CUSTOMER',
    'CLOSED_BY_HOST',
    'CUSTOMER_APPROVAL',
    'EXPIRED',
    'HOST_APPROVAL',
    'PAID',
    'PAYMENT_FAILED',
    'PAYMENT_PENDING',
    'PAYMENT_PROCESSING',
    'PAYOUT_COMPLETED',
    'PAYOUT_FAILED',
    'PAYOUT_PENDING'
);

-- eventtypes
-- DROP TYPE IF EXISTS eventtypes;
create type eventtypes as ENUM (
    'SYSTEM',
    'ACTION',
    'NOTIFICATION'
);

-- chattypes
create type chattypes as ENUM (
    'SPACE',
    'BOOKING',
    'SUPPORT',
    'VENUE'
);

-- eventstatuses
-- DROP TYPE IF EXISTS eventstatuses;
create type eventstatuses as ENUM (
    'ACTIVE',
    'EXPIRED',
    'PERFORMED'
);

-- zmqnodetypes
-- DROP TYPE IF EXISTS zmqnodetypes;
create type zmqnodetypes as ENUM (
    'MASTER_WORKER',
    'MASTER',
    'MINION',
    'WORKER'
);

--Create timezone enum from pg_timezone_names
-- DROP TYPE IF EXISTS timezones;
DO $$
  DECLARE temp text;
BEGIN
    SELECT INTO temp string_agg(DISTINCT quote_literal(name),',') FROM pg_timezone_names;
    EXECUTE 'CREATE TYPE timezones AS ENUM ('||temp||')';
END$$;

-- Select enum for testing
-- select enum_range(null::timezones);

-- zmq_state_types
create type zmq_state_types as ENUM (
    'NEW',
    'ALIVE',
    'FAILED',
    'DEAD'
);

-- zmq_endpoint_types
create type zmq_endpoint_types as ENUM (
    'BOTH',
    'BACKEND',
    'DATABASE'
);

-- invoicetypes
create type invoicetypes as enum (
    'INVOICE',
    'PAYOUT',
    'PROOF_OF_PAYMENT',
    'REFUND'
);

-- bookingaccountrelationtypes
create type bookingaccountrelationtypes as ENUM (
    'payer',
    'booker'
);

-- seo_entity_type
create type seo_entity_type as enum (
    'CITY',
    'REGION'
);

create type venuetype as enum (
    'BUSINESS',
    'SOCIAL'
);

create type eventscopes as enum (
    'ADMIN',
    'AUTHENTICATION',
    'BOOKING',
    'LOCATION'
);

-- migrate:down

drop type eventscopes;

drop type venuetype;

drop type seo_entity_type cascade;

drop type bookingaccountrelationtypes;

drop type invoicetypes;

drop type accountstates;

drop type spacebookingtypes;

drop type configurationtypes;

drop type featuretypes;

drop type imageentitytypes;

drop type orderitemtypes;

drop type organisationtypes;

drop type roletype cascade;

drop type systemservicetypes;

drop type orderstatuses;

drop type bookingorderitemtypes;

drop type orderitemstatuses;

drop type bookingstatuses;

drop type bookingtypes;

drop type orderstates;

drop type eventtypes;

drop type chattypes;

drop type eventstatuses;

drop type zmqnodetypes;

drop type timezones cascade;

drop type zmq_state_types cascade;

drop type zmq_endpoint_types cascade;
