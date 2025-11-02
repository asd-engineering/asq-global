select		true
from		account a
join		account_organisation_role aor on aor.account_id = a.account_id
join		organisation o on aor.organisation_id = o.organisation_id
left join	rel_organisation_collection roc on roc.organisation_id = o.organisation_id
left join	collection c on c.collection_id = roc.collection_id
where		a.account_id = :account_id
and			o.organisation_id = :organisation_id
and			case when :collection_id = 0 then c.collection_id is null else c.collection_id = :collection_id end;
