with _prepared_coupon_values(:values__names) as (
    values :values
)
update      coupon c
set         space_id = (
                case when (pcv.venue_id is not null) then null
                     else coalesce(pcv.space_id, c.space_id)
                end
            )
,           venue_id = (
                case when (pcv.space_id is not null) then null
                     else coalesce(pcv.venue_id, c.venue_id)
                end
            )
,           coupon_code = coalesce(pcv.coupon_code, c.coupon_code)
,           coupon_description = coalesce(pcv.coupon_description, c.coupon_description)
,           starts_from = coalesce(pcv.starts_from at time zone 'Europe/Amsterdam', c.starts_from)
,           expires_at = pcv.expires_at at time zone 'Europe/Amsterdam'
,           discount_percentage = coalesce(pcv.discount_percentage, c.discount_percentage)
,           usage_limit = coalesce(pcv.usage_limit, c.usage_limit)
,           is_active = coalesce(pcv.is_active, c.is_active)
,           is_multi_use = coalesce(pcv.is_multi_use, c.is_multi_use)
,           ts_updated = now()
from        _prepared_coupon_values pcv
where       c.coupon_id = :coupon_id
returning   c.*;
