-- Deletes `venue_feature` records with specified ids

delete from venue_feature vf
using       "feature" f
where       vf.feature_id = f.feature_id
and         vf.venue_id = :venue_id
and         vf.feature_id in :values
and         f.feature_type = 'VENUE'::featuretypes
returning   venue_id;
