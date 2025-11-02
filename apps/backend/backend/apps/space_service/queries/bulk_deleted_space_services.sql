-- Deletes `venue_service` records with specified ids

delete from venue_service
where       venue_service_id in :values
returning   venue_service_id;
