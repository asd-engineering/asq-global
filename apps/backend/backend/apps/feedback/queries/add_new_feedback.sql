-- Adds new feedback

insert into feedback(
    avatar_url, avatar_image_id, user_name, user_company_name, user_company_position, user_role, feedback
)
select  :avatar_url
,       :avatar_image_id
,       :user_name
,       :user_company_name
,       :user_company_position
,       :user_role
,       :feedback
returning *;
