-- Retrieves all `configuration` records

select
    c.configuration_id,
    c.configuration_type
from
    "configuration" c;
