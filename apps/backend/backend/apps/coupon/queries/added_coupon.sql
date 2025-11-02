with _prepared_coupon_values(:values__names) as (
    values :values
)
insert into coupon(
    venue_id
,   space_id
,   coupon_code
,   coupon_description
,   starts_from
,   expires_at
,   discount_percentage
,   usage_limit
,   is_active
,   is_multi_use
)
select  pcv.venue_id
,       pcv.space_id
,       pcv.coupon_code
,       pcv.coupon_description
,       pcv.starts_from at time zone 'Europe/Amsterdam'
,       pcv.expires_at at time zone 'Europe/Amsterdam'
,       pcv.discount_percentage
,       pcv.usage_limit
,       pcv.is_active
,       pcv.is_multi_use
from    _prepared_coupon_values pcv
returning   *;
