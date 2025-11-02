-- Update `organisation` record by organisation_id

with _updated_organisation as (
    update      organisation o
    set         organisation_type = case when is_update_allowed = true
                                    then coalesce(v.organisation_type, o.organisation_type)
                                    else o.organisation_type end
    ,           organisation_name = case when is_update_allowed = true
                                    then coalesce(v.organisation_name, o.organisation_name)
                                    else o.organisation_name end
    ,           coc = case when is_update_allowed = true
                      then coalesce(v.coc, o.coc)
                      else o.coc end
    ,           vat_rate = case when is_update_allowed = true
                           then coalesce(v.vat_rate, o.vat_rate)
                           else o.vat_rate end
    ,           vat_number = case when is_update_allowed = true
                             then coalesce(v.vat_number, o.vat_number)
                             else o.vat_number end
    ,           is_finance_coc_geo = case when is_update_allowed = true
                                     then coalesce(v.is_finance_coc_geo, o.is_finance_coc_geo)
                                     else o.is_finance_coc_geo end
    ,           finance_email = coalesce(v.finance_email, o.finance_email)
    ,           service_fee = coalesce(v.service_fee, o.service_fee)
    ,           coc_geo_id = case when is_update_allowed = true
                             then coalesce(v.coc_geo_id, o.coc_geo_id)
                             else o.coc_geo_id end
    ,           finance_geo_id = case when is_update_allowed = true
                                 then coalesce(v.finance_geo_id, o.finance_geo_id)
                                 else o.finance_geo_id end
    ,           ts_updated = now()
    from        (values :values) as v (:values__names)
    where       o.organisation_id = :organisation_id
    returning   o.*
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
,       o.is_update_allowed
,       :account_id as account_id
from    _updated_organisation o
left join geo g1 on o.coc_geo_id = g1.geo_id
left join geo g2 on o.finance_geo_id = g2.geo_id;
