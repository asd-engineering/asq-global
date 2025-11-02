-- migrate:up

create or replace function update_space_seo_details()
    returns trigger
    language plpgsql
    as $$
begin
    if tg_table_name = 'venue' then
        update  space_seo ss
        set     h1 = replace(h1, OLD.venue_name, NEW.venue_name)
        ,       h2 = replace(h2, OLD.venue_name, NEW.venue_name)
        ,       description = replace(description, OLD.venue_name, NEW.venue_name)
        ,       meta_title = replace(meta_title, OLD.venue_name, NEW.venue_name)
        ,       meta_description = replace(meta_description, OLD.venue_name, NEW.venue_name)
        from    "space" s
        where   ss.space_id = s.space_id
        and     s.venue_id = NEW.venue_id;

        update  space_seo_extra sse
        set     title = replace(title, OLD.venue_name, NEW.venue_name)
        ,       description = replace(description, OLD.venue_name, NEW.venue_name)
        from    "space" s
        where   sse.space_id = s.space_id
        and     s.venue_id = NEW.venue_id;

        update  space_faq sf
        set     question = replace(question, OLD.venue_name, NEW.venue_name)
        ,       answer = replace(answer, OLD.venue_name, NEW.venue_name)
        from    "space" s
        where   sf.space_id = s.space_id
        and     s.venue_id = NEW.venue_id;
    else
        update  space_seo ss
        set     h1 = replace(h1, OLD.internal_name, NEW.internal_name)
        ,       h2 = replace(h2, OLD.internal_name, NEW.internal_name)
        ,       description = replace(description, OLD.internal_name, NEW.internal_name)
        ,       meta_title = replace(meta_title, OLD.internal_name, NEW.internal_name)
        ,       meta_description = replace(meta_description, OLD.internal_name, NEW.internal_name)
        where   ss.space_id = NEW.space_id;

        update  space_seo_extra sse
        set     title = replace(title, OLD.internal_name, NEW.internal_name)
        ,       description = replace(description, OLD.internal_name, NEW.internal_name)
        where   sse.space_id = NEW.space_id;

        update  space_faq sf
        set     question = replace(question, OLD.internal_name, NEW.internal_name)
        ,       answer = replace(answer, OLD.internal_name, NEW.internal_name)
        where   sf.space_id = NEW.space_id;
    end if;

    return NEW;
end
$$;

create trigger trigger_space_internal_name_updated
    after update of internal_name on "space"
    for each row
    when (NEW.internal_name <> OLD.internal_name)
    execute procedure update_space_seo_details();

create trigger trigger_venue_name_updated
    after update of venue_name on venue
    for each row
    when (NEW.venue_name <> OLD.venue_name)
    execute procedure update_space_seo_details();

-- migrate:down

drop trigger trigger_space_internal_name_updated on "space";
drop trigger trigger_venue_name_updated on venue;
drop function update_space_seo_details();
