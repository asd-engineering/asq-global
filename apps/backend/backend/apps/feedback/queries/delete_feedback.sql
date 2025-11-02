-- Delete feedback record

delete from feedback where feedback_id = :feedback_id returning *;
