-- Inserts space `booking` record

with _prepared_booking_values(:values__names) as (
    values :values
),
_space_details(preparation_time, cleaning_time, order_cancellation_time, host_approval_time, space_booking_type, venue_id, is_prospect) as (
    select  s.preparation_time
    ,       s.service_break as cleaning_time
    ,       s.cancellation_th as order_cancellation_time
    ,       s.host_approval_th as host_approval_time
    ,       s.space_booking_type
    ,       s.venue_id
    ,       s.is_prospect
    from    "space" s
    ,       _prepared_booking_values p
    where   s.space_id = p.space_id
),
_preparation_time (preparation_time, cleaning_time, minutes_before_event_start) as (
    -- values from the user input overrule the space table values
    select  coalesce(pbv.preparation_time, sd.preparation_time, 0) as preparation_time
    ,       coalesce(pbv.cleaning_time, sd.cleaning_time, 0) as cleaning_time
    ,       extract(
                epoch from (pbv.booking_start at time zone :timezone - now() at time zone :timezone)
            ) / 60::int as minutes_before_event_start
    from    _prepared_booking_values pbv
    ,       _space_details sd
),
_inserted_booking as (
    insert into booking(
        space_id
    ,   organisation_id
    ,   booking_start
    ,   booking_end
    ,   preparation_time
    ,   cleaning_time
    ,   week_number
    ,   day_number
    ,   slot_start
    ,   slot_end
    ,   attendees
    ,   reservation_time
    ,   order_cancellation_time
    ,   ts_reservation_end
    ,   offer_validity_time
    ,   booking_status
    ,   booking_type
    ,   booking_meta
    ,   is_discount_applied
    ,   origin_id
    ,   is_on_change_mode
    )
    select      pbv.space_id
    ,           v.organisation_id
    ,           pbv.booking_start at time zone :timezone
    ,           pbv.booking_end at time zone :timezone
    ,           pt.preparation_time
    ,           pt.cleaning_time
    ,           extract(week from pbv.booking_start)
    ,           extract(isodow from pbv.booking_start)
    ,           pbv.booking_start at time zone :timezone - interval '1 minute' * pt.preparation_time
    ,           pbv.booking_end at time zone :timezone + interval '1 minute' * pt.cleaning_time
    ,           pbv.attendees_number
    ,           case when sd.space_booking_type = 'DIRECT' or :is_offer is true then
                    -- if there is more than 3 days before the event start, the reservation time is 3 days (4320 minutes)
                    case when pt.minutes_before_event_start - pbv.offer_validity_time > 0 then
                        pbv.offer_validity_time
                    -- otherwise the slot is reserved for the number of minutes left to the event start
                    else pt.minutes_before_event_start end
                else sd.host_approval_time * 60 end
    ,           coalesce(pbv.order_cancellation_time, sd.order_cancellation_time)
    -- for offers and instant bookings the reservation time is either system default or user provided
    -- for bookings on request reservation time is set the same as the host approval time
    ,           case when sd.space_booking_type = 'DIRECT' or :is_offer is true then
                    -- if there is more than 3 days before the event start, the reservation deadline is 3 days (4320 minutes)
                    case when pt.minutes_before_event_start - pbv.offer_validity_time > 0 then
                        (now() + interval '1 minute' * pbv.offer_validity_time)
                    -- otherwise the slot is reserved until the event start
                    else (now() + interval '1minute' * pt.minutes_before_event_start) end
                else (now() + interval '1 hour' * sd.host_approval_time)
                end
    ,           case when :is_offer is true then pbv.offer_validity_time end
    ,           case when :is_offer is true then 'PENDING'::bookingstatuses
                else 'DRAFT'::bookingstatuses
                end booking_status
    ,           pbv.booking_type
    ,           jsonb_build_object(
                    'coupon', row_to_json(cp),
                    'venue_working_time', array_to_json(array_agg(row_to_json(wt))),
                    'is_prospect_booking', sd.is_prospect
                )
    ,           case when :is_pending_for_discount is true then true
                when :coupon_id is not null then true
                else false end
    ,           coalesce(get_original_booking_id(:origin_id), :origin_id)
    ,           case when (:origin_id is not null and pbv.booking_type = 'REQUEST') then true else false end
    from        _prepared_booking_values pbv
    ,           _preparation_time pt
    ,           _space_details sd
    join        venue v on sd.venue_id = v.venue_id
    join lateral (  -- business hours of the booked space location
                    select _wt.week_day, _wt.open_time, _wt.close_time
                    from working_time _wt
                    join venue v on _wt.venue_id = v.venue_id
                    join space s on _wt.venue_id = s.venue_id
                    where _wt.venue_id = v.venue_id
                    and s.space_id = pbv.space_id
                ) as wt on true
    left join lateral (select c.* from coupon c where c.coupon_id = :coupon_id) as cp on true
    group by    pbv.space_id, v.organisation_id, pbv.booking_start, pbv.booking_end, pt.preparation_time, pt.cleaning_time
    ,           pbv.attendees_number, sd.space_booking_type, sd.host_approval_time, pbv.offer_validity_time
    ,           pbv.order_cancellation_time, sd.order_cancellation_time, cp.*, pt.minutes_before_event_start
    ,           sd.is_prospect, pbv.booking_type
    returning   *
)
select  b.*
,       s.internal_name as space_name
,       v.venue_name
,       to_char(b.booking_start at time zone :timezone, 'DD-MM-YYYY') as booking_date_as_string
,       to_char(b.booking_start at time zone :timezone, 'HH24:MI') as booking_start_as_string
,       to_char(b.booking_end at time zone :timezone, 'HH24:MI') as booking_end_as_string
from    _inserted_booking b
join    "space" s on b.space_id = s.space_id
join    venue v on s.venue_id = v.venue_id;
