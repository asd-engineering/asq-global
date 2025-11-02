-- Fetch `organisation` by specified `organisation_id`

with _organisation_id as (
    select  organisation_id
    from    account_organisation_role
    where   account_id = :account_id
),
_updated_organisation as (
    update  organisation o
    set     is_update_allowed = false
    ,       ts_updated = now()
    from    _organisation_id o2
    where   o.organisation_id = o2.organisation_id
    and     exists(
                select  1
                from    booking b
                where   b.organisation_id = o2.organisation_id
                and     (coalesce((b.booking_meta ->> 'is_prospect_booking')::boolean, false)) is false
            )
    returning is_update_allowed
)
select  o.organisation_id
,       o.organisation_type
,       o.organisation_name
,       o.coc
,       o.coc_geo_id
,       g1.address as "address"
,       g1.place_id
,       o.vat_number
,       o.vat_rate
,       o.is_finance_coc_geo
,       o.finance_geo_id
,       g2.address as "finance_address"
,       g2.place_id as finance_place_id
,       o.finance_email
,       o.service_fee
,       coalesce(
            (select is_update_allowed from _updated_organisation)
        ,   o.is_update_allowed
        ) as is_update_allowed
,       aor.account_id
,       orr.score as organisation_rating
from    organisation o
join    organisation_reliability_rating orr on o.organisation_id = orr.organisation_id
left join account_organisation_role aor on o.organisation_id = aor.organisation_id
left join geo g1 on o.coc_geo_id = g1.geo_id
left join geo g2 on o.finance_geo_id = g2.geo_id
where   aor.account_id = :account_id;
