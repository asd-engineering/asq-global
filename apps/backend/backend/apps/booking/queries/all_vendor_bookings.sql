select  b.booking_id
,       b.venue_id
,       b.space_id
,       b.week_number
,       b.day_number
,       b.slot_start
,       to_char(b.booking_start at time zone :timezone, 'HH24:MI') as start_time
,       b.slot_end
,       to_char(b.booking_end at time zone :timezone, 'HH24:MI') as end_time
,       b.attendees
,       b.reservation_time
,       b.ts_reservation_end
,       b.is_reservation_extended
,       b.is_on_dispute
,       b.is_discount_applied
,       b.is_afterpay_requested
,       b.meeting_name
,       b.meeting_description
,       b.booking_status
,       b.booking_type
,       b.is_visible
from    booking b
join    organisation o on b.organisation_id = o.organisation_id
join    account_organisation_role aor on o.organisation_id = aor.organisation_id
join    account a on aor.account_id = a.account_id
join    "space" s on b.space_id = s.space_id
where   a.account_id = :account_id
and     b.is_on_dispute is false
and     b.is_visible is true
and     b.booking_type <> 'OFFER'::bookingtypes
and     b.booking_status <> 'DRAFT'::bookingstatuses
and     b.is_deleted is false
and     s.is_deleted is false
and     b.is_on_change_mode is false
and     (
          case when :date_start is not null and :date_end is not null 
          then date(b.booking_start) between to_date(:date_start, 'DD-MM-YYYY') and to_date(:date_end, 'DD-MM-YYYY')
          else true
          end
        )
order by slot_start desc;
