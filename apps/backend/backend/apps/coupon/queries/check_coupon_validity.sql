-- Check coupon validity against some of the business rules:
--- coupon must be active (`is_active` = true)
--- `usage_limit` must not be exceeded
--- current timestamp must be greater or equal to `start_from`
--- `expires_at` timestamp must be greater or equal to the current timestamp
--- coupon must have not been already applied by the user
--- coupon must be either general (with no relation to any venue or space)
----- or relate to the venue/space it is being applied to

select      c.*
from        coupon c
left join   rel_account_coupon rac on c.coupon_id = rac.coupon_id and rac.account_id = :account_id
where       c.is_active is true
and         c.usage_limit > c.times_used
and         now() >= c.starts_from
and         ((c.expires_at is not null and now() <= expires_at) or c.expires_at is null)
and         case when (c.is_multi_use is false) then rac.coupon_id is null else true end
and         c.coupon_code = :coupon_code
and         (
                -- when space coupon is applied
                (:space_id = c.space_id)
                or
                -- when venue coupon is applied
                (
                    :space_id in (select s1.space_id from "space" s1 where s1.venue_id = c.venue_id)
                )
                -- when general coupon is applied
                or
                (
                    c.space_id is null and c.venue_id is null
                )
            );
