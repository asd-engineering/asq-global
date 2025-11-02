-- Fetch all venues with active spaces related to a SEO entity with specified slug

with total_venues as (
    select  v.*
    ,       array_to_json(array_agg(wt)) as working_time
    ,       array (
                select  i.image_url
                from    image i
                where   i.entity_id = v.venue_id
                and     i.entity_type = 'VENUE'::imageentitytypes
            ) as venue_images
    ,       min(s.half_day_price::float * (100 + o.service_fee::float) / 100) as min_price
    from    venue v
    join    organisation o on v.organisation_id = o.organisation_id
    join    "space" s on v.venue_id = s.venue_id
    join    working_time wt on v.venue_id = wt.venue_id
    join    geo g on v.geo_id = g.geo_id
    join    seo_city sc on g.seo_city_id = sc.seo_city_id
    left join venue_tag vt on v.venue_id = vt.venue_id
    left join tag t on vt.tag_id = t.tag_id
    left join tag_translation tt on t.tag_id = tt.tag_id
    where   sc.seo_city_slug = :slug
    and     s.is_active is true
    and     v.is_active is true
    and     case when :tag is not null then
                (
                    lower(tt.nl) = lower(:tag)
                    or lower(tt.en) = lower(:tag)
                )
                and vt.is_active is true
            else true end
    group by v.venue_id, v.venue_name
    order by v.venue_name
)
select  array_to_json(array_remove(array_agg(v.*), null)) as result
,   ceil(t.total_records::decimal / :size) as total_pages
from    (
            table  total_venues
            limit  :size
            offset case when :size is not null then (:page - 1) * :size else :size end
        ) v
right join (select count(*) from total_venues) t(total_records) on true
group by t.total_records;
