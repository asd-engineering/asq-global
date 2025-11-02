-- Update `organisation_reliability_rating` record

update  organisation_reliability_rating orr
set     score = case when :has_to_be_skipped then orr.score
                else
                    case when :is_increased then
                        case when orr.score < 10 then orr.score + 2 else orr.score end
                    else
                        case when orr.score > 0 then orr.score - 2 else orr.score end
                    end
                end
,       ts_updated = now()
from    organisation o
join    account_organisation_role aor on o.organisation_id = aor.organisation_id
join    account a on aor.account_id = a.account_id
join    booking b on o.organisation_id = b.organisation_id
where   a.account_id = :account_id
and     o.organisation_id = b.organisation_id
and     o.organisation_id = orr.organisation_id
and     b.booking_id = :booking_id
returning orr.*;
