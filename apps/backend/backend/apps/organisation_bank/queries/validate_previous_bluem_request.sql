-- Check `organisation_bank` that it is first request to validate IBAN data

select true
from   organisation_bank ob
where  ob.bank_ascription = :bank_ascription
and    ob.organisation_id = :organisation_id
and    ob.is_active = true;
