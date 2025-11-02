select  r.role_id
,       r.role_name
,       r.role_type
from    "role" r
where   r.role_type = :role_type;
