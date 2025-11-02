-- Retrieve space details for calendar event

select  s.space_name
,       s.internal_name
,       g.latitude
,       g.longitude
,       b.booking_id
,       booker.first_name
,       booker.last_name
,       booker.email
,       booker.phone
,       array_agg(
            json_build_object(
                'service_name', ss.system_service_name,
                'quantity', oi1.quantity
            )
        ) as order_items
,       sc.max_guests as seating_capacity
from    "space" s
join    venue v on s.venue_id = v.venue_id
join    geo g on v.geo_id = g.geo_id
join    booking b on s.space_id = b.space_id
left join    order_item oi1 on b.booking_id = oi1.booking_id and oi1.order_item_type = 'SERVICE'::bookingorderitemtypes
left join    system_service ss on oi1.reference_id = ss.system_service_id
left join    order_item oi2 on b.booking_id = oi2.booking_id and oi2.order_item_type = 'CONFIGURATION'::bookingorderitemtypes
left join    space_configuration sc on s.space_id = sc.space_id and sc.configuration_id = oi2.reference_id
join    rel_booking_account rba on b.booking_id = rba.booking_id and rba.relation_type = 'booker'::bookingaccountrelationtypes
join    account booker on rba.account_id = booker.account_id
where   :where
group by b.booking_id, s.space_name, s.internal_name, g.latitude, g.longitude, booker.first_name,
         booker.last_name, booker.email, booker.phone, sc.max_guests
order by b.booking_id;
