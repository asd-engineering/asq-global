select      c.*
from        coupon c
join        rel_account_coupon rac on c.coupon_id = rac.coupon_id
join        account a on rac.account_id = a.account_id
where       rac.account_id = :account_id
and         rac.is_used is false
and         case when :space_id is not null then
                (
                    (:space_id = c.space_id)
                    or
                    (
                        :space_id in (select s1.space_id from "space" s1 where s1.venue_id = c.venue_id)
                    )
                    or (c.space_id is null and c.venue_id is null)
                )
            else true end
order by    rac.ts_created desc
limit       1;
