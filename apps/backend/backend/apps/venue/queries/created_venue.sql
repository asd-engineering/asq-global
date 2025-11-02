-- Inserts new `venue` record

with _prepared_venue (:values__names) as (values :values),
_prepared_venue_working_time (:working_time_values__names) as (values :working_time_values),
inserted_venue as (
    insert into venue (:values__names, organisation_id)
    select  _prepared_venue.*
    ,       aor.organisation_id
    from    _prepared_venue
    ,       account_organisation_role aor
    where   aor.account_id = :account_id
    and     aor.organisation_id = :organisation_id
    returning venue.*
),
inserted_venue_working_time as (
    insert into working_time (:working_time_values__names, venue_id)
    select  _prepared_venue_working_time.*
    ,       inserted_venue.venue_id
    from    _prepared_venue_working_time
    ,       inserted_venue
    returning working_time.week_day
    ,         working_time.open_time
    ,         working_time.close_time
)
select  v.venue_id
,       v.venue_name
,       v.venue_description
,       v.venue_rules
,       v.geo_id
,       (
            select  array_to_json(array_agg(_wt))
            from    (
                        select  wt.week_day
                        ,       wt.open_time
                        ,       wt.close_time
                        from    inserted_venue_working_time wt
                    ) as _wt
        ) as working_time
,       v.organisation_id
,       o.organisation_name
,       v.allow_customer_catering
,       v.contact_name
,       v.contact_phone
,       v.contact_email
,       v.venue_slug
,       v.venue_url
,       v.venue_type
,       v.venue_meta_title
,       v.venue_meta_description
,       false as is_active
,       array[]::varchar[] as venue_images -- images are set separately after the venue is created
,       g.address
from    inserted_venue v
join    organisation o on v.organisation_id = o.organisation_id
join    geo g on v.geo_id = g.geo_id;
