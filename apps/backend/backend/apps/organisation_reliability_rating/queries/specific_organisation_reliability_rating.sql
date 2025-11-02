-- Fetch `organisation_reliability_rating` record

select  orr.*
from    organisation_reliability_rating orr
join    organisation o on orr.organisation_id = o.organisation_id
left join venue v on o.organisation_id = v.organisation_id
left join "space" s on v.venue_id = s.venue_id
where   :where;
