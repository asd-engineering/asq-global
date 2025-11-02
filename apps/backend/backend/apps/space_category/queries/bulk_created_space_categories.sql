-- Inserts or updates (on conflict) `space_category` records

with _inserted as (
insert into space_category (:values__names)
    values
        :values on conflict (space_id,
            category_id)
        do
        update
        set
            has_mandatory = excluded.has_mandatory,
            ts_updated = now()
        returning
            space_id,
            category_id,
            has_mandatory
)
    select
        i.*,
        c.category_name,
        c.category_description,
        c.category_json
    from
        _inserted i
    left join category c on i.category_id = c.category_id;
