insert into image (entity_id, entity_type, image_url, "order")
select      :entity_id
,           :entity_type
,           :image_url
,           0
where       case when :entity_type = 'SPACE' and :entity_id is not null then check_if_space_exists(:entity_id)
            when :entity_type = 'VENUE' and :entity_id is not null then check_if_venue_exists(:entity_id)
            else true end
returning   *;
