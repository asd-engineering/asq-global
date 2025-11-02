select  sf.space_id
,       sf.question
,       sf.answer
,       upper(sf.language) as language
from    space_faq sf
where   :where;
