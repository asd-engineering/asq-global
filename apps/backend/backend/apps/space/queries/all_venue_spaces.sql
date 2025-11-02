-- Retrieves all `space` records with specified `venue_id`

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
,       g.address
,       s.is_active
,       s.is_afterpay_allowed
,       s.min_guests
,       s.max_guests
,       s.is_payment_options_selectable
,       s.is_prospect
,       array_to_json(array_remove(array_agg(distinct sc), null)) as space_categories
,       array_to_json(array_remove(array_agg(distinct i), null)) as space_images
,       array_to_json(array_remove(array_agg(distinct sa), null)) as space_availability
,       v.venue_name
,       o.organisation_name
,       case when (st.space_id is not null) then true end as is_highlighted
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
join    geo g on v.geo_id = g.geo_id
left join lateral (
            select  _sc.space_id, _sc.has_mandatory
            ,       _c.category_id, _c.category_name, _c.category_description
            from    space_category _sc
            join    category _c on _sc.category_id = _c.category_id
            where   _sc.space_id = s.space_id
        ) sc on true
left join image i on s.space_id = i.entity_id and i.entity_type ='SPACE'::imageentitytypes
left join space_availability sa on s.space_id = sa.space_id and sa.slot_from >= now() -- slots from the past are not being selected
left join space_top st on s.space_id = st.space_id
where   s.venue_id = :venue_id
and     s.is_deleted is false
and     :show_only_active_clause
and     (select * from check_if_venue_exists(:venue_id))
group by s.space_id, g.address, s.is_active, s.half_day_price, o.vat_rate, o.service_fee, st.space_id,
         v.venue_name, o.organisation_name
order by s.half_day_price;
