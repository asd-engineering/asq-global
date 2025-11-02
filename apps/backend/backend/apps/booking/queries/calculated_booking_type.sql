select      s.space_booking_type
,           case when b.booking_id is null then null
            else
                case when b.origin_id is null then b.booking_status
                else
                    (
                        select  b2.booking_status
                        from    booking b2
                        where   b2.booking_id = get_original_booking_id(b.booking_id)
                    )
                end
            end original_booking_status
,           case when b.booking_id is null then null
            else
                case when b.origin_id is null then b.booking_type
                else
                    (
                        select  b2.booking_type
                        from    booking b2
                        where   b2.booking_id = get_original_booking_id(b.booking_id)
                    )
                end
            end original_booking_type
from        "space" s
left join   booking b on b.booking_id = :origin_id
where       s.space_id = :space_id;
