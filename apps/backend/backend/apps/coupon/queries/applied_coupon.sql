-- Applies valid coupon code:
--- coupon `times_applied` is incremented
--- add `rel_account_coupon` record

with created_relation as (
    insert into rel_account_coupon(account_id, coupon_id, times_used)
    select  :account_id, c.coupon_id, c.times_used
    from    coupon c
    where   c.coupon_id = :coupon_id
    returning *
)
update  coupon c
set     times_applied = c.times_applied + 1
,       ts_updated = now()
where   c.coupon_id = :coupon_id
returning c.*;
