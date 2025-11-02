with _inserted_tag as (
    insert into tag(importance)
    select :tag_importance
    returning *
),
_inserted_tag_translation as (
    insert into tag_translation(tag_id, nl, en)
    select  t.tag_id
    ,       :tag_name_nl
    ,       :tag_name_en
    from    _inserted_tag t
    returning *
)
select  t.tag_id
,       tt.nl
,       tt.en
,       t.importance
from    _inserted_tag t
join    _inserted_tag_translation tt on tt.tag_id = t.tag_id;
