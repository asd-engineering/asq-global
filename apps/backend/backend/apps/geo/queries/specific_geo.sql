-- Retrieves specific `geo` record by specified field

select  g.geo_id
,       g.place_id
,       g.longitude
,       g.latitude
,       g.city
,       g.street
,       g.street_number
,       g.region
,       g.address
,       g.postal_code
,       g.country_code
,       concat('/', slugify(g.region), '/', slugify(g.city)) as seo_entity_slug
from    geo g
where   :col = :col_value;
