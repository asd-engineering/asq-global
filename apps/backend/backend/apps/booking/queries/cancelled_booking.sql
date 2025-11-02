-- Update booking, order and order items statuses to `CANCELLED`

with updated_booking as (
    update      booking b
    set         cancellation_reason = :cancellation_reason
    ,           booking_status = 'CANCELLED'::bookingstatuses
    ,           is_deleted = :has_only_booking_updates_deleted
    ,           is_on_change_mode = false
    ,           ts_updated = now()
    where       b.booking_id = :booking_id
    or          b.booking_id in (
                    select  b2.booking_id
                    from    booking b2
                    where   b2.origin_id = :booking_id
                    and     b2.is_deleted is false
                )
    returning   b.*
),
updated_order_item as (
    update      order_item oi
    set         order_item_status = 'CANCELLED'::orderitemstatuses
    ,           refund_id= :refund_id
    ,           ts_updated = now()
    where       oi.booking_id = :booking_id
    or          oi.booking_id in (
                    select  b2.booking_id
                    from    booking b2
                    where   b2.origin_id = :booking_id
                    and     b2.is_deleted is false
                )
),
cancellation_initiator(is_cancelled_by_booker) as (
    select  true
    from    account a
    join    rel_booking_account rba on a.account_id = rba.account_id
    join    booking b on rba.booking_id = b.booking_id
    where   a.account_id = :account_id
    and     b.booking_id = :booking_id
    union
    select  false
    from    account a
    join    account_organisation_role aor on aor.account_id = a.account_id
    join    organisation o on o.organisation_id = aor.organisation_id
    join    booking b on b.organisation_id = o.organisation_id
    where   a.account_id = :account_id
    and	    b.booking_id = :booking_id
),
updated_order as (
    update      "order" o
    set         order_status = (
                    -- when order is paid
                    case when o.total_paid is not null and o.total_paid > 0 then
                        -- cancelled by host
                        case when not ci.is_cancelled_by_booker then 'REFUNDED'
                        -- cancelled by guest within the cancellation deadline
                        when ci.is_cancelled_by_booker and now() < o.ts_order_cancellation_dl then 'REFUNDED'
                        -- cancelled by guest outside the cancellation deadline (stays PAID)
                        else o.order_status end
                    -- when order is paid with 100% discount coupon
                    when o.total_paid is not null and (b.booking_meta -> 'coupon' ->> 'discount_percentage')::int = 100 and o.order_total = 0 then 'PAID'
                    -- when order is not paid
                    else
                        'CANCELLED'
                    end
                )::orderstatuses
    ,           order_state = (
                    case when ci.is_cancelled_by_booker then 'CLOSED_BY_CUSTOMER'::orderstates
                    else 'CLOSED_BY_HOST'::orderstates end
                )
    ,           refunded_total = :refunded_total
    ,           ts_order_dispute_dl = now()
    ,           is_on_change_mode = false
    ,           is_deleted = :has_only_booking_updates_deleted
    ,           ts_host_decline_action = case when (not ci.is_cancelled_by_booker and b.booking_type = 'REQUEST') then now() end
    ,           ts_updated = now()
    from        cancellation_initiator ci
    ,           updated_booking b
    where       (b.booking_id = :booking_id and b.booking_id = o.booking_id)
    or          o.booking_id in (
                    select  b2.booking_id
                    from    booking b2
                    where   b2.origin_id = :booking_id
                    and     b2.is_deleted is false
                )
)
select  b.*
from    updated_booking b;
