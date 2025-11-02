-- Inserts `booking` record

with _prepared_booking_values (:values__names) as (
    values :values
)
insert into booking(
    venue_id
,   space_id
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
,   origin_id
)
select  pbv.venue_id
,       null
,       v.organisation_id
,       pbv.booking_start at time zone :timezone
,       pbv.booking_end at time zone :timezone
,       null
,       null
,       (select extract(week from pbv.booking_start))
,       (select extract(isodow from pbv.booking_start))
,       pbv.booking_start at time zone :timezone - interval '1 minute' * 1
,       pbv.booking_end at time zone :timezone + interval '1 minute' * 1
,       pbv.attendees
,       pbv.offer_validity_time
,       pbv.order_cancellation_time
,       (now() at time zone 'utc') + interval '1 minute' * pbv.offer_validity_time
,       pbv.offer_validity_time
,       'PENDING'::bookingstatuses
,       'OFFER'::bookingtypes
,       (
            select  row_to_json(t) as booking_meta
            from    (
                        select  (
                                    select  array_to_json(array_agg(row_to_json(wt)))
                                    from    (
                                                select  _wt.week_day, _wt.open_time, _wt.close_time
                                                from    working_time _wt
                                                where   _wt.venue_id = pbv.venue_id
                                            ) wt
                       ) as venue_working_time
                    ) t
        )
,       :origin_id
from    _prepared_booking_values pbv
join    venue v on v.venue_id = pbv.venue_id
returning   booking_id
,           venue_id
,           space_id
,           week_number
,           slot_start
,           slot_end
,           day_number
,           attendees
,           reservation_time
,           order_cancellation_time
,           ts_reservation_end
,           is_reservation_extended
,           is_on_dispute
,           offer_validity_time
,           booking_status
,           booking_type
,           meeting_name
,           meeting_description
,           is_visible
,           booking_meta
,           origin_id;
