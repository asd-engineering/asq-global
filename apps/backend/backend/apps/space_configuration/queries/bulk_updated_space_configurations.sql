-- Updates `space_configuration` records with specified values

with updated as (
    update      space_configuration sc
    set         is_default = coalesce(v.is_default, sc.is_default)
    ,           configuration_price = coalesce(v.configuration_price, sc.configuration_price)
    ,           min_guests = coalesce(v.min_guests, sc.min_guests)
    ,           max_guests = coalesce(v.max_guests, sc.max_guests)
    from        (values :values) as v (:values__names)
    where       sc.configuration_id = v.configuration_id
    and         sc.space_id = :space_id
    returning   sc.space_id
    ,           sc.configuration_id
    ,           sc.is_default
    ,           sc.configuration_price
    ,           sc.min_guests
    ,           sc.max_guests
)
select  u.*
,       c.configuration_type
,       cl.label_id
from    updated u
join    "configuration" c on c.configuration_id = u.configuration_id
left join configuration_label cl on cl.configuration_id = u.configuration_id;
