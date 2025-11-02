with soft_deleted_venue as (
    update  venue v
    set     is_deleted = true
    where   v.venue_id = :venue_id
    returning v.*
)
select  v.*
,       array_to_json(array_agg(wt)) as working_time
,       array (
            select  i.image_url
            from    image i
            where   i.entity_id = v.venue_id
            and     i.entity_type = 'VENUE'
        ) as venue_images
from    soft_deleted_venue v
join    working_time wt on wt.venue_id = v.venue_id
group by v.venue_id, v.venue_name, v.venue_description, v.geo_id, v.organisation_id, v.allow_customer_catering,
         v.contact_name, v.contact_phone, v.contact_email, v.venue_hash, v.is_active, v.venue_type, v.venue_slug,
         v.venue_url, v.venue_meta_title, v.venue_meta_description, v.venue_rules, v.ts_created, v.ts_updated,
         v.is_deleted;
