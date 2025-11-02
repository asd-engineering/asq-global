-- migrate:up

create or replace view search_data as
    select  distinct on (space_id)
            s.space_id
    ,       s.space_name
    ,       s.venue_id
    ,       round(
                (s.half_day_price * (100 + o.vat_rate::int4) / 100
                +
                (s.half_day_price * o.service_fee::int4 / 100) * 1.21)::numeric
                , 2
            ) as half_day_price -- VAT & service fee included
    ,       s.space_booking_type
    ,       s.space_url
    ,       s.min_guests
    ,       s.max_guests
    ,       (
                select  array_to_json(array_agg(i_.image))
                from    (
                            select  i.image_meta -> 'url' as "image"
                            from    image as i
                            where   i.entity_type = 'SPACE'::imageentitytypes
                            and     i.entity_id = s.space_id
                            and     i.label_id = 1
                            order by i."order"
                ) as i_
            )::jsonb as images
    ,       (
                select  array_to_json(array_agg(sc_.category_id))
                from    (
                            select  sc.category_id
                            from    space_category as sc
                            where   s.space_id = sc.space_id
                ) as sc_
            )::jsonb as activities
    ,       (
                select  array_to_json(array_agg(svs_.system_service_id))
                from    (
                            select  vs.system_service_id
                            from    venue_service as vs
                            join    system_service ss using(system_service_id)
                            where   s.venue_id = vs.venue_id
                ) as svs_
            )::jsonb as facilities
    ,       (
                select  array_to_json(array_agg(feature_id))
                from    (
                            select  feature_id, space_id
                            from    venue_feature vf
                            join    "space" s on s.venue_id = vf.venue_id
                            union
                            select  feature_id, space_id
                            from    space_feature
                ) vsf
                where   vsf.space_id = s.space_id
            )::jsonb as features
    ,       (
                select  array_to_json(array_agg(c_.configuration_id))
                from    (
                            select  sc.configuration_id
                            from    space_configuration as sc
                            where   s.space_id = sc.space_id
                ) as c_
            )::jsonb as configurations
    ,       s.booking_limit
    ,       g.geo_id
    ,       g.city as city_name
    ,       g.region as region_name  -- added region_name
    ,       g.geom
    ,       s.book_before_min_th
    ,       s.book_before_max_th
    ,       s.internal_name
    ,       s.space_size
    ,       s.is_afterpay_allowed
    ,       c.slug as space_collection_slug
    ,       v.venue_type
    ,       v.venue_name
    ,       case when (st.space_id is not null) then true else false end as is_highlighted
    ,       s.ts_created
    from    "space" s
    join    venue v on v.venue_id = s.venue_id
    join    organisation o on v.organisation_id = o.organisation_id
    left join rel_organisation_collection roc on o.organisation_id = roc.organisation_id
    left join collection c on roc.collection_id = c.collection_id
    join    geo g on g.geo_id = v.geo_id
    left join space_top st on s.space_id = st.space_id
    where   s.is_active is true and v.is_active
;

-- migrate:down

drop view if exists search_data;
