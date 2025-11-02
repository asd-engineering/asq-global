select (
	select	json_agg(json_build_object('title', city_name, 'to', city_slug))
	from 	(
      			select	seo_city_name ->> 'nl' as city_name
      			,		seo_city_slug as city_slug
      			from	seo_city
      			order	by counter desc
      			limit	10
    ) as sorted_limited_cities
) as cities,
(
	select	json_agg(json_build_object('title', seo_region_name ->> 'nl', 'to', seo_region_slug) order by counter desc)
	from	seo_region
) as regions;
