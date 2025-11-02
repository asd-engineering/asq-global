-- Deletes `space_configuration` records with specified ids

delete from space_configuration
where       space_id = :space_id
and         configuration_id in :values
returning   space_id;
