update  coupon c
set     is_active = false
,       ts_updated = now()
where   c.coupon_id = :coupon_id
and     (
            c.venue_id is not null
            and
            c.venue_id in (
                select  v.venue_id
                from    venue v
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                where   a.account_id = :account_id
            )
        )
or      (
            c.space_id is not null
            and
            c.space_id in (
                select  s.space_id
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                where   a.account_id = :account_id
            )
        )
returning c.*;
