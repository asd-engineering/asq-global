-- Retrieves all `space` records with belong to a certain organisation collection with specified `collection_id`
-- (with optional filtering by `venue_id`)

with total_spaces as (
    select  s.*
    ,       array_to_json(array_remove(array_agg(distinct sc), null)) as space_categories
    ,       now() - s.ts_created < interval '2 month' as is_new
    from    "space" s
    join    venue v on s.venue_id = v.venue_id
    join    organisation o on v.organisation_id = o.organisation_id
    join    rel_organisation_collection roc on o.organisation_id = roc.organisation_id
    join    collection c on roc.collection_id = c.collection_id
    left join lateral (
            select  _sc.space_id, _sc.has_mandatory
            ,       _c.category_id, _c.category_name, _c.category_description
            from    space_category _sc
            join    category _c on _sc.category_id = _c.category_id
            where   _sc.space_id = s.space_id
        ) sc on true
    where   :where
    and     s.is_active = true
    group by s.space_id, s.is_active, s.half_day_price
    order by s.half_day_price
)
select  array_to_json(array_remove(array_agg(v.*), null)) as result
,       ceil(t.total_records::decimal / :size) as total_pages
from    (
            table  total_spaces
            limit  :size
            offset case when :size is not null then (:page - 1) * :size else :size end
        ) v
right join (select count(*) from total_spaces) t(total_records) on true
group by t.total_records;
