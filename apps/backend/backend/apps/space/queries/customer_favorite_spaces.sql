-- Retrieve favorite spaces for a user with specified `account_id`

select  s.*
,       (
            select  array_to_json(
                coalesce(array_agg(_sa) filter (where _sa is not null), '{}')
            )::jsonb
            from    (
                select  sa.slot_from
                ,       sa.slot_to
                ,       sa.is_opened
                from    space_availability sa
                where   sa.space_id = s.space_id
                and     sa.slot_from >= now() -- slots from the past are not being selected
            ) _sa
        ) as space_availability
from    rel_account_favorite_space as fs
join    "space" s on s.space_id = fs.space_id
where   fs.account_id = :account_id
and     s.is_deleted is false
and     s.is_active = true
order   by fs.ts_created
limit   :size
offset  case when :size is not null then (:page - 1) * :size else :size end;
