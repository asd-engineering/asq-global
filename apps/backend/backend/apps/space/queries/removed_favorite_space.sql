-- Delete space from the account favorites

delete from rel_account_favorite_space
where       account_id = :account_id::int
and         space_id = :space_id::int
returning   space_id;
