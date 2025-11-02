-- Returns number of the remaining venue services for the specified space within
-- the specified datetime range

select  vs.venue_service_id
,       vs.system_service_id
,       vs.max_inventory
,       vs.is_inventory_enabled
,       (
            select  greatest(
                        0
                    ,   coalesce(vs.max_inventory - sum(oi.quantity), vs.max_inventory)
                    )
            from    order_item as oi
            join    booking as b on b.booking_id = oi.booking_id
            where   oi.reference_id = vs.system_service_id
            and     tstzrange(
                        :booking_start
                    ,   :booking_end
                    ,   '[]'  -- strict range borders including
                    )
                    &&
                    tstzrange(
                        b.slot_start at time zone :timezone
                    ,   b.slot_end at time zone :timezone
                    ,   '()' -- not strict range borders excluding
                    )
            and     b.booking_status in ('PAID', 'PENDING')
            and		b.booking_id in (
                        select booking_id from booking where space_id in (
                                select space_id from "space" where venue_id = v.venue_id
                            )
                    )
            and     b.venue_id is null
            and     vs.venue_id = (select venue_id from space where space_id = :space_id)
            and     oi.order_item_type = 'SERVICE'::bookingorderitemtypes
            and     case when :booking_id is not null then b.booking_id != :booking_id else true end
        ) as remaining_inventory
from    venue_service as vs
join    system_service ss on vs.system_service_id = ss.system_service_id
join    venue v on vs.venue_id = v.venue_id
where   vs.venue_id = (select venue_id from space where space_id = :space_id)
and     vs.is_enabled = true
limit   :size
offset  case when :size is not null then (:page - 1) * :size else :size end;
