update      city_seo cs
set         h1 = case when (:h1 is not null) then :h1 else cs.h1 end
,           h2 = case when (:h2 is not null) then :h2 else cs.h2 end
,           description = case when (:description is not null) then :description else cs.description end
where       cs.city_id = :city_id and cs.language = :locale
returning   cs.city_id as location_id
,           cs.h1
,           cs.h2
,           cs.description
,           cs.meta_title
,           cs.meta_description
,           upper(cs.language) as language;
