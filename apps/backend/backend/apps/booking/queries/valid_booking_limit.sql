-- Check booking against the `space` record booking_limit threshold

select      case when s.booking_limit = 0 then true
            else count(b.booking_id) < s.booking_limit end
from        booking b
join        "space" s on s.space_id = b.space_id
where       b.space_id = :space_id
and         (
                (b.booking_start at time zone :timezone)::date = (:booking_start at time zone :timezone)::date
                and b.booking_status not in ('CANCELLED', 'EXPIRED', 'DRAFT')
            )
and         case when :booking_id is not null then b.booking_id != :booking_id else true end
group by    s.booking_limit;
