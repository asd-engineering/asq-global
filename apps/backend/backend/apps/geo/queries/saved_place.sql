-- Inserts new `geo` and `geo_json` records

with _prepared_geo_data (:values__names) as (values :values),
_inserted_geo_record as (
    insert into geo (:values__names, geom)
    select  _prepared_geo_data.*
    ,       ST_SetSRID (ST_MakePoint (longitude, latitude), 4326) as geom
    from    _prepared_geo_data
    on conflict (place_id)
    do update
    set     latitude = excluded.latitude
    ,       longitude = excluded.longitude
    ,       city = excluded.city
    ,       street = excluded.street
    ,       street_number = excluded.street_number
    ,       region = excluded.region
    ,       address = excluded.address
    ,       postal_code = excluded.postal_code
    ,       geom = ST_SetSRID (ST_MakePoint (excluded.longitude, excluded.latitude), 4326)
    ,       country_code = excluded.country_code
    ,       ts_updated = now()
    returning *
),
_inserted_geo_json_record as (
    insert into geo_place_json (geo_id, geo_place_json)
    select i.geo_id, :raw
    from _inserted_geo_record i
    on conflict (geo_id)
    do update
    set     geo_place_json = :raw
    ,       ts_updated = now()
    returning *
)
select  g.*
from    _inserted_geo_record g;
