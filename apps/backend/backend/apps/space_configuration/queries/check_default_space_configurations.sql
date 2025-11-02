-- Return space default configuration ID

select  sc.configuration_id
from    space_configuration sc
where   sc.space_id = :space_id
and     sc.is_default is true;
