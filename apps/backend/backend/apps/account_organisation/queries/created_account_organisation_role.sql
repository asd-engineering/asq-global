-- Inserts `account_organisation_role` record

insert into account_organisation_role(account_id, organisation_id, role_id)
values      (:account_id, :organisation_id, :role_id)
returning   account_id, organisation_id, role_id;
