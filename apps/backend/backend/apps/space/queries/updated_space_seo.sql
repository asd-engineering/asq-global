update      space_seo ss
set         h1 = case when (:h1 is not null) then :h1 else ss.h1 end
,           h2 = case when (:h2 is not null) then :h2 else ss.h2 end
,           description = case when (:description is not null) then :description else ss.description end
where       ss.space_id = :space_id and ss.language = :locale
returning   ss.space_id
,           ss.h1
,           ss.h2
,           ss.description
,           ss.meta_title
,           ss.meta_description
,           upper(ss.language) as language;
