update      space s
set         is_deleted = true
,           is_active = false
,           ts_updated = now()
where       s.space_id = :space_id
returning   *;
