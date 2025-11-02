-- Deletes all `rel_collection_social_media` records with specified collection_id

delete from rel_collection_social_media
where       collection_id = :collection_id;
