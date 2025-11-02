-- Get all required details for the booking calculation

select  json_build_object(
            'short_day_price', s.short_day_price,
            'half_day_price', s.half_day_price,
            'day_price', s.day_price,
            'full_day_price', s.full_day_price,
            'coupon', row_to_json(c.*),
            'discount_rate', coalesce(s.discount_percentage, 0),
            'configuration_price_service_fee_excluded', sc.configuration_price,
            'service_fee_rate', o.service_fee,
            'vat_rate', o.vat_rate,
            'order_items', case when :has_services then array_to_json(
                array_agg(
                    json_build_object(
                        'order_item_price_service_fee_excluded', (
                            case when vs.venue_service_order_type = 'PER_HOUR' then vs.price * :booking_duration
                            else vs.price end
                        ),
                        'reference_id', vs.system_service_id,
                        'vat_rate', vs.vat_rate,
                        'venue_service_order_type', vs.venue_service_order_type
                    )
                )
            ) else '[]' end,
            'is_reservations_limit_reached', (
                select  count(1) >= :reservation_limit
                from    booking b
                join    rel_booking_account rba on b.booking_id = rba.booking_id
                where   rba.account_id = :account_id
                and     b.booking_status = 'PENDING'::bookingstatuses
                and     b.is_afterpay_requested is false
                and     b.is_on_change_mode is false
                and     not :is_booking_edit_mode
            )
        ) as calculation_details
from    "space" s
join    space_configuration sc on s.space_id = sc.space_id
join    venue v on v.venue_id = s.venue_id
join    organisation o on o.organisation_id = v.organisation_id
left join   venue_service vs on vs.venue_id = v.venue_id
left join   coupon c on c.coupon_id = :coupon_id
where   s.space_id = :space_id
and     sc.configuration_id = :configuration_id
        -- get services if provided
and     case when :has_services is true then (vs.system_service_id in :service_ids) else true end
group by s.short_day_price, s.half_day_price, s.day_price, s.full_day_price, s.discount_percentage,
         sc.configuration_price, o.vat_rate, o.service_fee, c.*;
