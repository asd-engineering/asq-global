-- Updates `space` record with specified `space_id`

with _prepared_space (:values__names) as (values :values),
updated_space as (
    update  "space"s
    set     internal_name = coalesce(p.internal_name, s.internal_name)
    ,       space_description = coalesce(p.space_description, s.space_description)
    ,       access_instructions = coalesce(p.access_instructions, s.access_instructions)
    ,       booking_limit = coalesce(p.booking_limit, s.booking_limit)
    ,       space_size = coalesce(p.space_size, s.space_size)
    ,       has_discount = coalesce(p.has_discount, s.has_discount)
    ,       discount_description = coalesce(p.discount_description, s.discount_description)
    ,       discount_percentage = coalesce(p.discount_percentage, s.discount_percentage)
    ,       wifi_name = coalesce(p.wifi_name, s.wifi_name)
    ,       wifi_code = coalesce(p.wifi_code, s.wifi_code)
    ,       space_booking_type = coalesce(p.space_booking_type, s.space_booking_type)
    ,       cancellation_th = coalesce(p.cancellation_th, s.cancellation_th)
    ,       book_before_min_th = coalesce(p.book_before_min_th, s.book_before_min_th)
    ,       host_approval_th = coalesce(p.host_approval_th, s.host_approval_th)
    ,       short_day_price = coalesce(p.short_day_price, s.short_day_price)
    ,       day_price = coalesce(p.day_price, s.day_price)
    ,       half_day_price = coalesce(p.half_day_price, s.half_day_price)
    ,       full_day_price = coalesce(p.full_day_price, s.full_day_price)
    ,       service_break = coalesce(p.service_break, s.service_break)
    ,       preparation_time = coalesce(p.preparation_time, s.preparation_time)
    ,       is_afterpay_allowed = coalesce(p.is_afterpay_allowed, s.is_afterpay_allowed)
    ,       is_payment_options_selectable = coalesce(p.is_payment_options_selectable, s.is_payment_options_selectable)
    ,       is_active = coalesce(p.is_active, s.is_active)
    ,       ts_updated = now()
    from    _prepared_space p
    where   s.space_id = :space_id
    and     check_if_space_exists(:space_id)
    returning   s.*
)
select      us.*
,           (
                select  array_to_json(coalesce(array_agg(_sa) filter (where _sa is not null), '{}'))::jsonb
                from    (
                            select  sa.slot_from
                            ,       sa.slot_to
                            ,       sa.is_opened
                            from    space_availability sa
                            where   sa.space_id = us.space_id
                            and     sa.slot_from >= now() -- slots from the past are not being selected
                        ) _sa
            ) as space_availability
from        updated_space us;
