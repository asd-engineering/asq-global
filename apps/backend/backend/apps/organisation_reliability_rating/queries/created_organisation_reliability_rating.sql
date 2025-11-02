-- Inserts new `organisation_reliability_rating` record

insert into organisation_reliability_rating(organisation_id, score)
select  :organisation_id
,       10  -- fresh new rating is always top rating 10 points
returning *;
