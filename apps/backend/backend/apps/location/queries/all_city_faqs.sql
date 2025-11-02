select  cf.city_id
,       cf.question
,       cf.answer
,       upper(cf.language) as language
from    city_faq cf
where   :where;
