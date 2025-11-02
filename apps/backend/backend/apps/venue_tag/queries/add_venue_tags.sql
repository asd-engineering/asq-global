with _tags(:values__names) as (values :values),
_deleted_venue_tags as (
    delete from venue_tag where venue_id = :venue_id
),
_inserted_venue_tags as (
    insert into venue_tag(venue_id, tag_id, is_active)
    select  :venue_id
    ,       t.tag_id
    ,       true
    from    _tags t
    where   t.tag_id is not null
    on conflict (venue_id, tag_id)
    do          update
    set         is_active = true
    ,           ts_updated = now()
    returning 	*
)
select  t.tag_id
,       tt.nl
,       tt.en
,       1 as importance -- not needed so mocked
,       true as is_active
from    tag t
join    tag_translation tt on t.tag_id = tt.tag_id
where   t.tag_id in (select tag_id from _tags);
