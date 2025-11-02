-- Retrieve location (space or venue) chat participants

select      a.*, aor.organisation_id, r.role_type, i.image_url as avatar_image
from        account a
join   		account_organisation_role aor on a.account_id = aor.account_id
join        organisation o on aor.organisation_id = o.organisation_id
join        "role" r on aor.role_id = r.role_id
left join   "image" i on a.account_id = i.entity_id and i.entity_type = 'ACCOUNT'::imageentitytypes
left join   venue v on o.organisation_id = v.organisation_id
left join   space s on v.venue_id = s.venue_id
where       case when :venue_id is not null then v.venue_id = :venue_id else true end
and         case when :space_id is not null then s.space_id = :space_id else true end;
