-- Add space to favorite spaces

insert into rel_account_favorite_space(account_id, space_id)
values (:account_id, :space_id)
returning account_id, space_id;
