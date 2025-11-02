-- Retrieves specific `configuration` record with specified `configuration_id`

select
    c.configuration_id,
    c.configuration_type
from
    "configuration" c
where
    c.configuration_id = :configuration_id;
