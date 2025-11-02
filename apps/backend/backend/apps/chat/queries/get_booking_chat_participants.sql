-- Retrieve booking chat participants

-- guest side (booking creator and payer)
select      a.*, aor.organisation_id, r.role_type, i.image_url as avatar_image
from        booking b
join   		rel_booking_account rba on b.booking_id = rba.booking_id
join   		account a on rba.account_id = a.account_id
left join   account_organisation_role aor on aor.account_id = a.account_id
left join   organisation o on o.organisation_id = aor.organisation_id
left join	"role" r on r.role_id = aor.role_id
left join   "image" i on a.account_id = i.entity_id and i.entity_type = 'ACCOUNT'::imageentitytypes
where       b.booking_id = :booking_id
and         a.account_id != :account_id
union all
-- organisation side (vendor and team members)
select      a.*, aor.organisation_id, r.role_type, i.image_url as avatar_image
from        booking b
join   		organisation o on b.organisation_id = o.organisation_id
join        account_organisation_role aor on aor.organisation_id = o.organisation_id
join        account a on a.account_id = aor.account_id
join        "role" r on r.role_id = aor.role_id
left join   "image" i on a.account_id = i.entity_id and i.entity_type = 'ACCOUNT'::imageentitytypes
where       b.booking_id = :booking_id
and         a.account_id != :account_id;
