-- Inserts new `order` record for space booking

with _deleted_previous_change_requests as (
    update  "order" o
    set     order_status = 'CANCELLED'::orderstatuses
    ,       order_state = 'CLOSED_BY_CUSTOMER'::orderstates
    ,       is_on_change_mode = false
    ,       is_deleted = true
    ,       ts_updated = now()
    where   case when :origin_id is not null then
                o.booking_id = (
                    select  booking_id
                    from    booking
                    where   booking_id = :origin_id
                    and     origin_id is not null
                    and     booking_status = 'PENDING'::bookingstatuses
                )
            else false end
)
insert into "order"(
    booking_id
    ,   order_subtotal
    ,   service_fee
    ,   service_fee_vat
    ,   service_fee_total
    ,   vat_total
    ,   order_total_vat_excl
    ,   order_total
    ,   refunded_total
    ,   discount_total
    ,   order_status
    ,   order_state
    ,   ts_host_approval_dl
    ,   ts_order_cancellation_dl
    ,   ts_offer_validity_dl
    ,   order_dispute_th
    ,   order_meta
    ,   payout_total
    ,   is_on_change_mode
)
select
        b.booking_id
,       :order_subtotal
,       :service_fee
,       :service_fee_vat
,       :service_fee_total
,       :vat_total
,       :order_total_vat_excl
,       :order_total
,       0.0
,       :discount_total
,       b.booking_status::text::orderstatuses -- order status is the same as booking status
,       case when b.booking_type = 'REQUEST' then 'HOST_APPROVAL'::orderstates
        else 'PAYMENT_PENDING'::orderstates
        end order_state
,       -- set host approval deadline only for bookings on request
        case when b.booking_type != 'REQUEST' then null
        else (now() + interval '1 hour' * s.host_approval_th)
        end ts_host_approval_dl
,       -- order cancellation time is taken from input if it is set by vendor
        -- or from the space table otherwise
        case when :order_cancellation_time is not null then (b.booking_start - interval '1 hour' * :order_cancellation_time)
        else (b.booking_start - interval '1 hour' * b.order_cancellation_time)
        end ts_order_cancellation_dl
,       case when :offer_validity_time is not null then (now() + interval '1 hour' * :offer_validity_time) end
,       :order_dispute_time
,       coalesce(:order_meta, null)
,       :payout_total
,       case when :origin_id is not null then true else false end
from    booking b
join    "space" s on b.space_id = s.space_id
where   b.booking_id = :booking_id
and     (select check_if_space_exists(:space_id))
returning *;
