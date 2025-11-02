-- Mark user coupon as used

update  rel_account_coupon rac
set     is_used = true
,       times_used = c.times_used + 1
,       ts_updated = now()
from    coupon c
where   rac.account_id in (
            select  a.account_id
            from    account a
            join    rel_booking_account rba on a.account_id = rba.account_id
            join    booking b on rba.booking_id = b.booking_id
            where   b.booking_id = :booking_id
            and     b.booking_status = 'PAID'::bookingstatuses
        )
and     rac.coupon_id = (
            select  c.coupon_id
            from    coupon c
            join    booking b on c.coupon_id = (b.booking_meta -> 'coupon' ->> 'coupon_id')::int4
            where   b.booking_id = :booking_id
            and     b.booking_status = 'PAID'::bookingstatuses
        )
and     rac.coupon_id = c.coupon_id;
