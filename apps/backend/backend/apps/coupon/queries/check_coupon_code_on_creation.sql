select      c.*
from        coupon c
where       c.coupon_code = :coupon_code
and         case when (:space_id is not null) then
                c.space_id = :space_id
            else
                c.venue_id = :venue_id
            end;
