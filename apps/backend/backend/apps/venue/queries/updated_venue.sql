-- Updates `venue` record with specified `venue_id`

with _prepared_venue (:values__names) as (values :values),
_prepared_venue_working_time (:working_time_values__names) as (values :working_time_values),
updated_venue as (
    update  venue v
    set     venue_name = coalesce(p.venue_name, v.venue_name)
    ,       venue_description = coalesce(p.venue_description, v.venue_description)
    ,       venue_rules = coalesce(p.venue_rules, v.venue_rules)
    ,       geo_id = coalesce(p.geo_id, v.geo_id)
    ,       allow_customer_catering = coalesce(p.allow_customer_catering, v.allow_customer_catering)
    ,       contact_name = coalesce(p.contact_name, v.contact_name)
    ,       contact_phone = coalesce(p.contact_phone, v.contact_phone)
    ,       contact_email = coalesce(p.contact_email, v.contact_email)
    ,       venue_type = coalesce(p.venue_type, v.venue_type)
    ,       is_active = coalesce(p.is_active, v.is_active)
    ,       ts_updated = now()
    from    _prepared_venue p
    where   v.venue_id = :venue_id
    returning v.*
),
-- delete working time records only if there are working_time_values present
deleted_venue_working_time as (
    delete from working_time
    where       venue_id = :venue_id
    and         exists(select 1 from _prepared_venue_working_time p where p.week_day is not null)
),
updated_venue_working_time as (
    insert into working_time (:working_time_values__names, venue_id)
    select  _prepared_venue_working_time.*
    ,       updated_venue.venue_id
    from    _prepared_venue_working_time
    ,       updated_venue
    where   _prepared_venue_working_time.week_day is not null
    on conflict (venue_id, week_day)
    do update
    set
        open_time = coalesce(excluded.open_time::int, working_time.open_time),
        close_time = coalesce(excluded.close_time::int, working_time.close_time),
        ts_updated = now()
    returning venue_id, week_day, open_time, close_time
)
select  uv.*
,       (
            select  array_to_json(coalesce(array_agg(wt) filter (where wt is not null), '{}'))
            from    (
                        select  week_day
                        ,       open_time
                        ,       close_time
                        from    updated_venue_working_time
                        where   venue_id = uv.venue_id
                    ) as wt
        ) as working_time
,       array   (
                    select  i.image_url
                    from    image i
                    where   i.entity_id = uv.venue_id
                    and     i.entity_type = 'VENUE'::imageentitytypes
                ) as venue_images
from    updated_venue uv;
