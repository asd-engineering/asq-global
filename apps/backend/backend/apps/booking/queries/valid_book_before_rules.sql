-- Check booking slots against the `space` record book_before fields thresholds

select  case when
            now() at time zone :timezone > (
                :booking_start at time zone :timezone - interval '1 hour' * s.book_before_min_th
            )
        then false else true end book_before_min_is_valid
,       case when
            now() at time zone :timezone < (
                :booking_start at time zone :timezone - interval '1 hour' * s.book_before_max_th
            )
        then false else true end book_before_max_is_valid
from    "space" s
where   s.space_id = :space_id;
