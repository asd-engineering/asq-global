-- Fetch `organisation_bank` actual the last record by organisation_id

select  ob.*
from    organisation_bank ob
where   ob.organisation_id = :organisation_id
and     ob.is_active = true
order by ob.ts_created desc
limit   1;
