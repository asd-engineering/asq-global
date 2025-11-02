-- Checks if provided booking attendees number fits the space configuration
-- Returns true if fits, false otherwise

select  :attendees between sc.min_guests and sc.max_guests
from    space_configuration sc
where   check_if_space_exists(:space_id)
and     sc.space_id = :space_id
and     case when :configuration_id is not null then sc.configuration_id = :configuration_id
        else sc.configuration_id = (
            select  sc2.configuration_id
            from    space_configuration sc2
            where   sc2.space_id = :space_id
            and     sc2.is_default is true
        ) end;
