-- Check booking attendees against the selected space configuration max guests

select      :attendees <= sc.max_guests
from        "space" s
join        space_configuration sc on s.space_id = sc.space_id
where       s.space_id = :space_id
and         sc.configuration_id = :space_configuration_id;
