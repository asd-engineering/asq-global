-- Delete space_availability records

delete from space_availability sa
using       rel_space_availability_calendar rsac
where       sa.space_id = :space_id
and         rsac.space_availability_id = sa.space_availability_id
and         rsac.calendar_id = :calendar_id
-- Remove records only if there are no other active synchronized calendars
-- which are referring the same `space_availability` records
and         not exists (
                select  1
                from    rel_space_availability_calendar rsac1
                join    space_calendar sc on rsac1.calendar_id = sc.calendar_id
                where   rsac.space_availability_id = rsac1.space_availability_id
                and     rsac.calendar_id != rsac1.calendar_id
                and     sc.is_synchronized is true
            );
