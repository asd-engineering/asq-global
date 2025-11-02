-- Inserts or updates `coc` record

with _prepared_coc (:values__names) as (values :values)
insert into coc (:values__names, last_check)
select      pc.coc
,           pc.coc_json
,           now()
from        _prepared_coc pc
on conflict (coc)
do update
set         coc = coalesce(excluded.coc, coc.coc)
,           coc_json = coalesce(excluded.coc_json, coc.coc_json)
,           last_check = now()
,           ts_updated = now()
returning   coc_id
,           coc
,           coc_json
,           last_check;
