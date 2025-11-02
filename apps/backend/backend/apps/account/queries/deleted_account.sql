update      account a
set         email = concat('deleted_', a.account_id, '_', a.email)
,           phone = null
,           email_verified = false
,           phone_verified = false
,           ts_updated = now()
,           is_deleted = true
where       a.account_id = :account_id
returning   a.*;
