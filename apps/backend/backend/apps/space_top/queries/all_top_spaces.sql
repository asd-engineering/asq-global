-- Retrieves all `space_top` records with joined `space` records

select  s.space_id
,       s.venue_id
,       s.space_name
,       s.internal_name
,       s.space_description
,       s.space_reference
,       s.access_instructions
,       s.booking_limit
,       s.space_size
,       s.has_discount
,       s.discount_percentage
,       s.discount_description
,       s.wifi_name
,       s.wifi_code
,       s.space_booking_type
,       s.cancellation_th
,       s.book_before_min_th
,       s.book_before_max_th
,       s.host_approval_th
,       s.short_day_price
,       round(
            (s.half_day_price * (100 + o.vat_rate::int4) / 100
            +
            s.half_day_price * o.service_fee::int4 / 100 * 1.21)::numeric
            , 2
        ) as half_day_price
,       s.day_price
,       s.full_day_price
,       s.preparation_time
,       s.service_break
,       s.space_url
,       s.is_active
,       s.is_afterpay_allowed
,       s.is_payment_options_selectable
,       s.is_prospect
,       v.venue_name
,       o.organisation_name
,       s.min_guests
,       s.max_guests
,       array_to_json(array_remove(array_agg(distinct sc), null)) as space_categories
,       array_to_json(array_remove(array_agg(distinct i), null)) as space_images
,       true as is_highlighted
,       now() - s.ts_created < interval '2 month' as is_new
,       (
            select exists(
                select  1
                from    rel_account_favorite_space fs
                where   fs.space_id = s.space_id
                and     fs.account_id = :account_id
            )
        ) as is_favorite
from    "space" s
join    venue v on v.venue_id = s.venue_id
join    organisation o on v.organisation_id = o.organisation_id
left join lateral (
            select  _sc.space_id, _sc.has_mandatory
            ,       _c.category_id, _c.category_name, _c.category_description
            from    space_category _sc
            join    category _c on _sc.category_id = _c.category_id
            where   _sc.space_id = s.space_id
        ) sc on true
left join image i on s.space_id = i.entity_id and i.entity_type ='SPACE'::imageentitytypes
join    space_top st on s.space_id = st.space_id
where   s.is_active = true
group   by s.space_id, s.is_active, s.half_day_price, o.vat_rate, o.service_fee, st.rank, v.venue_name,
           o.organisation_name
order   by st.rank;
