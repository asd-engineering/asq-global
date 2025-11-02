-- Edit feedback record

with old_feedback as (
    select  f.avatar_image_id
    from    feedback f
    where   f.feedback_id = :feedback_id
)
update  feedback f
set     user_name = coalesce(:user_name, f.user_name)
,       user_company_name = :user_company_name
,       user_company_position = :user_company_position
,       user_role = coalesce(:user_role, f.user_role)
,       feedback = coalesce(:feedback, f.feedback)
,       avatar_url = case when (:is_avatar_changed is true) then :avatar_url else f.avatar_url end
,       avatar_image_id = case when (:is_avatar_changed is true) then :avatar_image_id else f.avatar_image_id end
where   f.feedback_id = :feedback_id
returning
        f.feedback_id
,       f.user_name
,       f.user_company_name
,       f.user_company_position
,       f.user_role
,       f.feedback
,       f.avatar_url
-- do not return image ID in case the avatar is not changed to not trigger the image deletion
,       case when (:is_avatar_changed is true) then (select avatar_image_id from old_feedback) end as avatar_image_id;
