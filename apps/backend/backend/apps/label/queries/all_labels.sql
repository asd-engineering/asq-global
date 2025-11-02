-- Retrieves all `labels`
select
    label.label_id,
    label.label_name,
    label.description,
    label.domain
from
    label;
