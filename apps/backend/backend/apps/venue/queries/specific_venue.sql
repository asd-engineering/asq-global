-- Retrieves specific `venue` record with specified `where` clause

select  v.*
,       g.place_id
,       array_to_json(array_agg(wt)) as working_time
,       g.address
,       array (
            select  i.image_url
            from    image i
            where   i.entity_id = v.venue_id
            and     i.entity_type = 'VENUE'
        ) as venue_images
,       case when i2 is not null then i2.image_url
        else i.image_url
        end host_avatar_link
from    venue v
join    geo g on v.geo_id = g.geo_id
join    working_time wt on v.venue_id = wt.venue_id
join    organisation o on v.organisation_id = o.organisation_id
-- join the vendor image if exists
join    account_organisation_role aor_vendor on o.organisation_id = aor_vendor.organisation_id
and     aor_vendor.role_id in (select role_id from role where role_type = 'OWNER'::roletype or role_type = 'VENUE_MANAGER'::roletype)
left join   image i on i.entity_id = aor_vendor.account_id and i.entity_type = 'ACCOUNT'::imageentitytypes
-- join the venue manager image if exists
left join    account_organisation_role aor_manager on o.organisation_id = aor_manager.organisation_id
and     aor_manager.role_id = (select role_id from role where role_type = 'VENUE_MANAGER'::roletype)
left join   image i2 on i2.entity_id = aor_manager.account_id and i2.entity_type = 'ACCOUNT'::imageentitytypes
where   :where
group by v.venue_id, g.address, i.image_url, i2.*, i2.image_url, g.place_id;
