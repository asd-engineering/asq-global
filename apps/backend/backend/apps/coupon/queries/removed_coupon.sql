with removed_account_coupon_relation as (
    delete
    from    rel_account_coupon rac
    where   rac.account_id = :account_id
    and     rac.coupon_id = :coupon_id
    and     rac.is_used is false
    returning rac.coupon_id
)
select  c.*
from    coupon c
join    removed_account_coupon_relation rac on c.coupon_id = rac.coupon_id
where   c.coupon_id = rac.coupon_id;
