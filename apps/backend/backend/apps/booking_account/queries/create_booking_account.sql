-- Insert `rel_booking_account` record

with inserted_booking_account as (
    insert into rel_booking_account(account_id, booking_id, relation_type)
    select  :account_id, :booking_id, :relation_type
    returning *
)
select  a.*
from    account a
join    inserted_booking_account iba on iba.account_id = a.account_id;
