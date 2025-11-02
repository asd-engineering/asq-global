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
-- for the space prices the `only_advertised_prices` flag is defining whether to show
-- original space prices (false) or space prices with the organisation service fee included (true)
,       case when :only_advertised_prices is false then s.short_day_price
        else s.short_day_price::float * (100 + o.service_fee::float) / 100 end short_day_price
,       case when :only_advertised_prices is false then s.half_day_price
        else s.half_day_price::float * (100 + o.service_fee::float) / 100 end half_day_price
,       case when :only_advertised_prices is false then s.day_price
        else s.day_price::float * (100 + o.service_fee::float) / 100 end day_price
,       case when :only_advertised_prices is false then s.full_day_price
        else s.full_day_price::float * (100 + o.service_fee::float) / 100 end full_day_price
,       s.preparation_time
,       s.service_break
,       s.space_url
,       g.address
,       s.is_active
,       s.is_deleted
,       s.is_afterpay_allowed
,       s.is_payment_options_selectable
,       s.is_prospect
,       array_to_json(array_remove(array_agg(distinct i3), null)) as space_images
,       array_to_json(array_remove(array_agg(distinct sa), null)) as space_availability
,       array_to_json(array_remove(array_agg(distinct sc), null)) as space_categories
,       (
            select exists(
                select  1
                from    rel_account_favorite_space fs
                where   fs.space_id = s.space_id
                and     fs.account_id = :account_id
            )
        ) as is_favorite
,       o.vat_rate as vat_rate  -- VAT rate from the parent organisation
,       o.service_fee as service_fee_rate  -- Service fee rate from the parent organisation
,       i.image_url as host_avatar_link
-- check if the current request user is owner of the space (vendor or manager)
,       case when :account_id = aor_vendor.account_id or :account_id = aor_manager.account_id then
        true else false end is_current_user_owner
,       v.venue_name
,       o.organisation_name
,       now() - s.ts_created < interval '2 month' as is_new
from    "space" s
join    venue v on v.venue_id = s.venue_id
join    organisation o on v.organisation_id = o.organisation_id
-- join the host record
left join    account_organisation_role aor_vendor on o.organisation_id = aor_vendor.organisation_id
and     aor_vendor.role_id = (select role_id from role where role_type = 'OWNER'::roletype)
left join    account_organisation_role aor_manager on o.organisation_id = aor_manager.organisation_id
and     aor_manager.role_id = (select role_id from role where role_type = 'VENUE_MANAGER'::roletype)
-- join most relevant host image (last created)
left join lateral (
            select  i.image_url
            from    image i
            where   i.entity_id = aor_vendor.account_id
            or      i.entity_id = aor_manager.account_id
            and     i.entity_type = 'ACCOUNT'::imageentitytypes
            order   by ts_created desc
            limit   1
        ) as i on true
join    geo g on v.geo_id = g.geo_id
left join lateral (
            select  _sc.space_id, _sc.has_mandatory
            ,       _c.category_id, _c.category_name, _c.category_description
            from    space_category _sc
            join    category _c on _sc.category_id = _c.category_id
            where   _sc.space_id = s.space_id
        ) sc on true
left join image i3 on s.space_id = i3.entity_id and i3.entity_type ='SPACE'::imageentitytypes
left join space_availability sa on s.space_id = sa.space_id and sa.slot_from >= now() -- slots from the past are ignored
where   :where
group by s.space_id, g.address, i.image_url, o.vat_rate, o.service_fee,
         aor_vendor.account_id, aor_manager.account_id, v.venue_name, o.organisation_name;
