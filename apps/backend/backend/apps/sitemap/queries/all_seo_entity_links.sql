-- Fetch URLs for the sitemap

-- select all SEO entity URLs where counter is bigger than 1
select  'locations' || sr.seo_region_slug as url, sr.ts_created, sr.ts_updated
from    seo_region sr
where   sr.counter > 0
union
select  'locations' || sc.seo_city_slug as url, sc.ts_created, sc.ts_updated
from    seo_city sc
where   sc.counter > 0;
-- uncomment if paginated URLs are needed for the sitemap
-- union
-- select number of the location pages
-- select  'locations?page=' || p.pages
-- from	(
-- 			select 	generate_series(1, ceil(count(1)::decimal / :/size)) as pages
-- 			from	seo_city sc
-- 			where	s.counter > 0
-- 		) as p
