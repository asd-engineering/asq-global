-- Filtering and/or searching venue spaces within pagination

with _requested_geom(geom) as (
    select case when :distance is not null then ST_MakePoint(:longitude, :latitude)::geography end as geom
),
_spaces as (
    select  s.*
    ,       coalesce(sac.is_available, false) as is_available
    ,       (
                select exists(
                    select  1
                    from    rel_account_favorite_space fs
                    where   fs.space_id = s.space_id
                    and     fs.account_id = :account_id
                )
            ) as is_favorite
    from    search_data s
    join    _requested_geom rg on true
    -- Join available spaces only (rest is false)
    left join lateral (
        select  distinct on (space_id) true as is_available
        -- Check if space booking limit is not surpassed
        from (
            select  case when s.booking_limit = 0 then true
                    else count(b.booking_id) < s.booking_limit end as is_available
            from    booking as b
            where   b.space_id = s.space_id
            and     b.booking_status not in ('CANCELLED', 'EXPIRED')
            and     (b.booking_start at time zone :timezone)::date = :booking_start::date
        ) sbl
        -- Check if space availability has records to overrule venue working time
        left join lateral (
            select  sa.slot_from
            ,       sa.slot_to
            ,       sa.is_opened
            from    space_availability sa
            where   sa.space_id = s.space_id
        ) _sa on true
        -- Space must not be booked at the selected slots
        where space_id not in (
            select  space_id
            from    booking as b
            where   tstzrange(
                        :booking_start
                    ,   :booking_end
                    ,   '[]'
                    )
                    &&
                    tstzrange(
                        b.slot_start at time zone :timezone
                    ,   b.slot_end at time zone :timezone
                    ,   '()'
                    )
            and     b.booking_status in ('PAID', 'PENDING')
            and     b.venue_id is null
            and     b.space_id = s.space_id
        )
        -- Filter for booking limit
        and sbl.is_available is true
        -- Filter for book before min rule
        and now() at time zone :timezone <= :booking_start - interval '1 hour' * s.book_before_min_th
        -- Filter for book before max rule
        and now() at time zone :timezone >= :booking_start - interval '1 hour' * s.book_before_max_th
        -- Filter for space availability
        and case
            -- when space has overlapping availability CLOSED slots - return false filter (not available)
            when
                tstzrange(:booking_start, :booking_end, '[]')
                &&
                tstzrange(_sa.slot_from at time zone :timezone, _sa.slot_to at time zone :timezone, '()')
                and _sa.is_opened is false
            then false
            -- when space has overlapping availability OPENED slots - return true filter (is available)
            when
                tstzrange(:booking_start, :booking_end, '[]')
                &&
                tstzrange(_sa.slot_from at time zone :timezone, _sa.slot_to at time zone :timezone, '()')
                and _sa.is_opened is true
            then true
            -- if no overlapping availability slots - check the venue working time
            else
            (
                select  count(wts.working_time_id) > 0
                from    working_time as wts
                where   wts.venue_id = s.venue_id
                and     wts.week_day = (select extract(isodow from :booking_start))
                and     (extract(hour from :booking_start) * 60) + extract(minute from :booking_start) >= wts.open_time
                and     (extract(hour from :booking_end) * 60) + extract(minute from :booking_end) <= wts.close_time
            )
        end
    -- set to false in case you do not want to check for availability
    ) sac on (case when :booking_start is null or :booking_end is null then false else true end)
    :search_by_filters
    and         case when :distance is not null then
                    ST_DWithin(s.geom::geography, rg.geom::geography, :distance::int)
                else true end
    order by    s.half_day_price
    ,           s.space_name
),
_venues as (
    select      v.venue_id
    ,           v.venue_name
    ,           v.venue_url
    ,           (
                    select  array_to_json(array_agg(i_.image))
                    from    (
                                select  i.image_url as "image"
                                from    image as i
                                where   i.entity_type = 'VENUE' and i.entity_id = v.venue_id
                                order   by i."order"
                            ) as i_
                )::jsonb as images
    ,           g.latitude::float4
    ,           g.longitude::float4
    ,           g.address
    ,           g.city
    ,           (
                    select  min(s.half_day_price)::float
                    from    _spaces as s
                    where   s.venue_id = v.venue_id
                ) as starting_price
    ,           (
                    select  array_to_json(array_agg(_wt))
                    from    (
                                select  wt.week_day
                                ,       wt.open_time
                                ,       wt.close_time
                                from    working_time as wt
                                where   wt.venue_id = v.venue_id
                            ) as _wt
                )::jsonb as working_time
    ,           (
                    select  array_to_json(array_agg(vf_.feature_id))
                    from    (
                                select  vf.feature_id
                                from    venue_feature as vf
                                where   v.venue_id = vf.venue_id
                            ) as vf_
                )::jsonb as features
    ,           json_agg(
                    jsonb_build_object(
                        'space_id', s.space_id,
                        'space_name', s.space_name,
                        'internal_name', s.internal_name,
                        'space_url', s.space_url,
                        'booking_type', s.space_booking_type,
                        'images', s.images,
                        'activities', s.activities,
                        'configurations', s.configurations,
                        'facilities', s.facilities,
                        'features', s.features,
                        'half_day_price', s.half_day_price,
                        'is_available', s.is_available,
                        'attendees', jsonb_build_object(
                            'min_guests', s.min_guests,
                            'max_guests', s.max_guests
                        ),
                        'space_size', s.space_size,
                        'is_afterpay_allowed', s.is_afterpay_allowed,
                        'is_highlighted', s.is_highlighted,
                        'is_new', now() - s.ts_created < interval '2 month',
                        'is_favorite', s.is_favorite
                    )
                )::jsonb as spaces
    ,           v.venue_type
    ,           orr.score as organisation_rating
    from        venue v
    join        (
                    select distinct on (_s.space_id) _s.*  -- remove space duplications
                    from    _spaces _s
                ) s on s.venue_id = v.venue_id
    join        geo as g on g.geo_id = v.geo_id
    join        organisation o on v.organisation_id = o.organisation_id
    join        organisation_reliability_rating orr on o.organisation_id = orr.organisation_id
    group by    v.venue_id, v.venue_name, g.latitude, g.longitude, g.address, g.geom, orr.score, g.city
    order by    orr.score desc
),
_venues_filtered_by_tag as (
    select  distinct on (v.venue_id) v.*
    from    _venues v
    left join   venue_tag vt on v.venue_id = vt.venue_id
    left join   tag t on vt.tag_id = t.tag_id
    left join   tag_translation tt on t.tag_id = tt.tag_id
    where       case when :tag is not null then
                    (
                        lower(tt.nl) = lower(:tag)
                        or lower(tt.en) = lower(:tag)
                    )
                    and vt.is_active
                else true end
)
select  v.*
from    _venues_filtered_by_tag v
order   by v.organisation_rating desc, v.starting_price;
