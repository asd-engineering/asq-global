-- Inserts new `organisation` record

with inserted_organisation as (
    insert into organisation (:values__names) values :values
    returning   *
)
select  o.organisation_id
,       o.organisation_type
,       o.organisation_name
,       o.coc
,       o.coc_geo_id
,       g1.address as "address"
,       o.vat_number
,       o.vat_rate
,       o.is_finance_coc_geo
,       o.finance_geo_id
,       g2.address as "finance_address"
,       o.finance_email
,       o.service_fee
,       :account_id as account_id
from    inserted_organisation o
left join geo g1 on o.coc_geo_id = g1.geo_id
left join geo g2 on o.finance_geo_id = g2.geo_id;
