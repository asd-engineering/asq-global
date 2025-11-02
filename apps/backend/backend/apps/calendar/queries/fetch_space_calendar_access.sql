-- Fetch space_calendar_access record(s) matching the where clause

select      sca.*
from        space_calendar_access sca
join        "space" s on sca.space_id = s.space_id
join        venue v on s.venue_id = v.venue_id
join        organisation o on v.organisation_id = o.organisation_id
join        account_organisation_role aor on o.organisation_id = aor.organisation_id
join        account a on aor.account_id = a.account_id
left join   booking b on s.space_id = b.space_id
left join   space_calendar sc on s.space_id = sc.space_id
where       :where
group by	sca.space_calendar_access_id;
