select  v.*
,       array_to_json(array_agg(wt)) as working_time
,       g.address
,       g.place_id
,       array (
            select  i.image_url
            from    image i
            where   i.entity_id = v.venue_id
            and     i.entity_type = 'VENUE'::imageentitytypes
        ) as venue_images
,       count(distinct s.space_id) as spaces_count
from    venue v
join    organisation o on o.organisation_id = v.organisation_id
left join rel_organisation_collection roc on o.organisation_id = roc.organisation_id
left join collection c on roc.collection_id = c.collection_id
left join account_organisation_role aor on o.organisation_id = aor.organisation_id
join    geo g on v.geo_id = g.geo_id
join    working_time wt on v.venue_id = wt.venue_id
left join "space" s on v.venue_id = s.venue_id and s.is_active is true
where   :where
group by v.venue_id, g.address, g.place_id;
