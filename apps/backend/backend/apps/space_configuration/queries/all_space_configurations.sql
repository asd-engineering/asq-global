-- Retrieves all `space_configuration` records with specified `space_id`

select  sc.space_id
,       sc.configuration_id
,       sc.is_default
,       case when :only_advertised_prices is false then sc.configuration_price
        else sc.configuration_price::float * (100 + o.service_fee::float) / 100 end configuration_price
,       sc.max_guests
,       sc.min_guests
,       c.configuration_type
from    space_configuration sc
join    "configuration" c on sc.configuration_id = c.configuration_id
join    "space" s on sc.space_id = s.space_id
join    venue v on s.venue_id = v.venue_id
join    organisation o on v.organisation_id = o.organisation_id
where   (select check_if_space_exists (:space_id))
and     sc.space_id = :space_id;
