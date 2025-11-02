-- Update status and total paid of the specific `order` record

with updated_order as (
    update      "order" o
    set         order_status = case when (b.is_afterpay_requested and b.booking_status = 'PASSED') then
                    o.order_status
                else coalesce(:order_status, o.order_status) end
    ,           order_state = coalesce(:order_state, o.order_state)
    ,           total_paid = round(o.total_paid + :total_paid, 2)
    ,           ts_updated = now()
    from        booking b
    where       o.order_id = :order_id
    and         o.booking_id = b.booking_id
    returning   o.*
)
select      o.*
,           json_build_object(
                'booking_id', b.booking_id
            , 	'booking_start', b.booking_start at time zone :timezone
            , 	'booking_end', b.booking_end at time zone :timezone
            ,	'venue_name', coalesce(v.venue_name, v2.venue_name)
            ,	'space_name', s.internal_name
            ,   'payment_invoice_id', i.invoice_id
            ,   'attendees', b.attendees
            ) as booking
from        updated_order o
join        booking b on b.booking_id = o.booking_id
-- join booker account
join        rel_booking_account rba1 on b.booking_id = rba1.booking_id
            and rba1.relation_type = 'booker'::bookingaccountrelationtypes
join        account as booker on rba1.account_id = booker.account_id
left join   venue v on b.venue_id = v.venue_id  -- if venue booking
left join   "space" s on b.space_id = s.space_id
left join   venue v2 on s.venue_id = v2.venue_id  -- if space booking
join        organisation org on b.organisation_id = org.organisation_id
join        geo g on org.coc_geo_id = g.geo_id
left join   invoice i on i.order_id = o.order_id and i.invoice_type = 'INVOICE'::invoicetypes;
