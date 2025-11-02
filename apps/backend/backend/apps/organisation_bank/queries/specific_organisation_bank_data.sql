-- Inserts `organisation_bank` record
with _prepared_organisation_bank (
    :values__names
) as (
    values :values)
insert into organisation_bank (:values__names, organisation_id)
select
    _pob.bank_ascription::varchar,
    _pob.iban::varchar,
    _pob.account_type::varchar,
    _pob.is_joined_account::boolean,
    _pob.country_name::varchar,
    _pob.is_active::boolean,
    _pob.bluem_info::xml,
    (select organisation_id
     from account_organisation_role aor
     where aor.account_id = :account_id::INT)
from
    _prepared_organisation_bank _pob
returning
    organisation_bank_id,
    organisation_id,
    bank_ascription,
    iban,
    is_active,
    account_type,
    is_joined_account,
    country_name;
