-- Retrieve all `feedback` records

select  f.feedback_id
,       f.avatar_url
,       f.user_name
,       f.user_company_name
,       f.user_company_position
,       f.user_role
,       f.feedback
from    feedback f
order by f.feedback_id;
