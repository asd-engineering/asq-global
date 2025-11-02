select      c.*
from        coupon c
where       c.coupon_code = :coupon_code
and         (
                c.space_id in (
                    select  s.space_id
                    from    "space" s
                    join    venue v on s.venue_id = v.venue_id
                    join    organisation o on v.organisation_id = o.organisation_id
                    where   o.organisation_id = :organisation_id
                )
                or
                c.venue_id in (
                    select  v.venue_id
                    from    venue v
                    join    organisation o on v.organisation_id = o.organisation_id
                    where   o.organisation_id = :organisation_id
                )
            )
and         c.coupon_id <> :coupon_id;
