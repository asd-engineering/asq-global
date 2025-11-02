-- migrate:up
set search_path to asq,public;

create or replace function add_payer_data(
    email_ varchar
,   phone_ varchar
,   first_name_ varchar
,   last_name_ varchar
,   booking_id_ int
,   organisation_ varchar
,   address_ text
)
returns account as $$
declare result account;
begin
    if (select count(a.*) from account a where a.email = email_ or a.phone = phone_) > 0 then
        insert into rel_booking_account(account_id, booking_id, relation_type, organisation, address)
        values(
                 (select a.account_id from account a where a.email = email_ or a.phone = phone_ limit 1)
    ,            booking_id_
    ,            'payer'::bookingaccountrelationtypes
    ,            organisation_
    ,            address_
        );
    else
      insert into account (
            email
        ,   phone
        ,   first_name
        ,   last_name
        ,   email_verified
        ,   is_subscribed
        ,   locale
        ,   phone_verified
        ,   is_pending_update
        ,   account_state
        )
        values (
            email_
        ,   phone_
        ,   first_name_
        ,   last_name_
        ,   true
        ,   false
        ,   'NL'  -- default system locale
        ,   false
        ,   false
        -- default account state is booker
        ,  'BOOKER'::accountstates
        );
        insert into rel_booking_account(account_id, booking_id, relation_type, organisation, address)
        values(
                 (select a.account_id from account a where a.email = email_ or a.phone = phone_)
    ,            booking_id_
    ,            'payer'::bookingaccountrelationtypes
    ,            organisation_
    ,            address_
        );
    end if;

    select a.* into result from account a where a.email = email_ or a.phone = phone_;
    return result;
end
$$
language PLPGSQL;

-- migrate:down

drop function add_payer_data;
