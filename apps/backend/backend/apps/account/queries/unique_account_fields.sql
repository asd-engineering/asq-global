-- Retrieves specific `account` record
-- with specified `email` or `phone`

select  a.email
,       a.phone
from    account a
where   a.email = :email
or      a.phone = :phone;
