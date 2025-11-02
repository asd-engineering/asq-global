with availability_slots as (
	select	sa.slot_from at time zone :timezone as slot_from
	,		sa.slot_to at time zone :timezone as slot_to
	,		sa.space_id
	,		sa.slot_name
	,		sa.slot_description
	,       sa.is_opened
	,		array_agg(sub.intervals ORDER BY sub.intervals) as closed_labels
	from	space_availability sa
	join	"space" s on s.space_id = sa.space_id
	join    venue v on v.venue_id = s.venue_id,
	lateral
    (
    	select	case when lead(gs) OVER (order by gs) is null and extract(hour from gs) = 0
                then 1440
                else (extract(hour from gs) * 60 + extract(minute from gs))::int
                end as intervals
     	from 	generate_series(
     				sa.slot_from at time zone :timezone, sa.slot_to at time zone :timezone, interval '5 minutes'
 				) gs
 	) sub
	where	:where
	group by sa.slot_from, sa.slot_to, sa.space_id, sa.slot_name, sa.slot_description, sa.is_opened
),
selected_venue_working_time as (
	select	distinct on (wt.week_day)
			wt.week_day
	,		wt.open_time
	,		wt.close_time
	from	working_time wt
	join	venue v on wt.venue_id = v.venue_id
	join	"space" s on s.venue_id = v.venue_id
	where	:where
),
selected_space_bookings as (
	select	b.slot_start at time zone :timezone as slot_start
	,		b.slot_end at time zone :timezone as slot_end
	,		b.booking_status
	,		s.space_id
	,		s.space_name
	,		i.image_url as space_main_image
	,       o.order_state
	,       b.booking_id
	,       b.booking_start at time zone :timezone as booking_start
	,		b.booking_end at time zone :timezone as booking_end
	,       s.booking_limit
	,		array_agg(sub.intervals ORDER BY sub.intervals) as closed_labels
	from	booking b
	join	"space" s on b.space_id = s.space_id
	join    venue v on v.venue_id = s.venue_id
	join	image i on s.space_id = i.entity_id and i.entity_type = 'SPACE' and i."order" = 0
	join    "order" o on b.booking_id = o.booking_id,
	lateral
    (
    	select	case when lead(gs) OVER (order by gs) is null and extract(hour from gs) = 0
                then 1440
                else (extract(hour from gs) * 60 + extract(minute from gs))::int
                end as intervals
     	from 	generate_series(
     				b.slot_start at time zone :timezone, b.slot_end at time zone :timezone, interval '5 minutes'
 				) gs
 	) sub
	where	:where
	and     case when :booking_id is not null then b.booking_id != :booking_id else true end
	group by b.slot_start, b.slot_end, b.booking_status, s.space_id, s.space_name, i.image_url, o.order_state,
            b.booking_id, b.booking_start, b.booking_end, s.booking_limit
	order by b.slot_start
)
select	    to_char(d."day", 'YYYY-MM-DD') as "day"
,			extract(week from d."day") = extract(week from now() at time zone :timezone) as is_in_current_week
,			extract(month from d."day") not between :first_month and :last_month  as is_in_another_month
,			d."day" = date(now() at time zone :timezone) as is_today
-- the day is partially closed when the availability labels are not the same as the working time labels
,			coalesce(ul.unnested_labels <> coalesce(ud.unnested_days, '{}'), false) as is_day_partially_closed
-- the day is fully closed when the availability labels are the same as the working time labels
,			coalesce(ul.unnested_labels = coalesce(ud.unnested_days, '{}'), false) as is_day_fully_closed
,			(
				select	json_agg(
					json_build_object(
						'space_id', _b.space_id,
						'space_name', _b.space_name,
					    'booking_limit', _b.booking_limit,
						'space_main_image', _b.space_main_image,
						'booking_start', to_char(_b.booking_start, 'YYYY-MM-DD HH24:MI'),
						'booking_end', to_char(_b.booking_end, 'YYYY-MM-DD HH24:MI'),
					    'slot_start', to_char(_b.slot_start, 'YYYY-MM-DD HH24:MI'),
					    'slot_end', to_char(_b.slot_end, 'YYYY-MM-DD HH24:MI'),
						'booking_status', _b.booking_status,
					    'order_state', _b.order_state,
					    'booking_id', _b.booking_id,
						'closed_labels', _b.closed_labels
					)
				)
				from	selected_space_bookings _b
				where	_b.slot_start::date = d."day"::date
			) as space_bookings
,			(
				select	json_agg(
					json_build_object(
						'space_id', _sa.space_id,
						'slot_from', to_char(_sa.slot_from, 'YYYY-MM-DD HH24:MI'),
						'slot_to', to_char(_sa.slot_to, 'YYYY-MM-DD HH24:MI'),
						'slot_name', _sa.slot_name,
						'slot_description', _sa.slot_description,
					    'is_opened', _sa.is_opened,
						'closed_labels', _sa.closed_labels
					)
				)
				from	availability_slots _sa
				where	_sa.slot_from::date = d."day"::date
			) as space_availability
,			extract(isodow from d."day"::date) = any(
				select	_wt.week_day
				from	selected_venue_working_time _wt
			) as is_venue_working_day
from		(
				select	generate_series(
	            	-- generate series of day within the given months (+/- 10 days before and after)
					-- for example, if the given months are September and October ([9, 10]) then the generated series
					-- will look like the following:
					-- '2022-08-22' <-- 10 days before 1st of September
					-- '2022-08-27'
					-- '2022-08-28'
					-- ...
					-- '2022-10-31' <-- last day of October
					-- '2022-11-01'
					-- ...
					-- '2022-11-11' <-- 11 days after 31st of October
					date(:year::text || '-' || :first_month::text || '-01') - interval '10 days',
					case when (:last_month < :first_month) then
						date((:year + 1)::text || '-' || :last_month::text || '-01') + interval '1 month 10 days'
					else
						date(:year::text || '-' || :last_month::text || '-01') + interval '1 month 10 days'
					end,
					'1 day'
	            ) "day"
			) as d
join lateral (
				select	array_agg(distinct unnested.labels order by unnested.labels) as unnested_labels
				from 	(
							select	unnest(closed_labels) as labels
			                from    availability_slots
			                where   is_opened is false
			                and     closed_labels is not null
			                and     date(slot_from) = d."day"
			            ) unnested
			) as ul on true
join lateral (
				select	array_agg(unnested.days) as unnested_days
				from 	(
							select	generate_series(open_time, close_time, 5) as days
							from	selected_venue_working_time
			                where   extract(isodow from d."day"::date) = week_day
			            ) unnested
			) as ud on true
group by    d."day", ul.unnested_labels, ud.unnested_days
order by    d."day";
