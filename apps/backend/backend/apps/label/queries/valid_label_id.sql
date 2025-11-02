-- Retrieves specific `label` record with specified `label_id`
select
    label.label_id
from
    label
where
    label.label_id = :label_id;
