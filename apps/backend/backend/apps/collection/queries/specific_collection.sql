-- Fetch `collection` by specified `where` clause

select  c.collection_id
,       c.collection_name
,       i.image_id
,       c.slug
,       c.promo_text -> lower(:locale) as promo_text
,       c.about_us -> lower(:locale) as about_us
,       c.website
,       c.has_public_page
from    collection c
join    rel_organisation_collection roc on c.collection_id = roc.collection_id
join    organisation o on roc.organisation_id = o.organisation_id
left join account_organisation_role aor on o.organisation_id = aor.organisation_id
left join account a on aor.account_id = a.account_id
left join lateral (
            select  *
            from    image
            where   entity_id = c.collection_id
            and     entity_type = 'ORGANISATION'::imageentitytypes
            order   by ts_created desc
            limit   1
        ) i on true
where   :where;
