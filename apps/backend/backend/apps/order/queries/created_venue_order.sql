-- Inserts `order` record for the whole venue booking

insert into "order"(
booking_id
,       order_subtotal
,       service_fee
,       service_fee_vat
,       service_fee_total
,       vat_total
,       order_total_vat_excl
,       order_total
,       refunded_total
,       order_status
,       order_state
,       ts_host_approval_dl
,       ts_order_cancellation_dl
,       ts_offer_validity_dl
,       order_dispute_th
,       order_meta
)
select
b.booking_id
,       0.0 -- order_subtotal is to be calculated by the trigger function
,       0.0 -- service_fee is to be calculated by the trigger function
,       0.0 -- service_fee_vat is to be calculated by the trigger function
,       0.0 -- service_fee_total is to be calculated by the trigger function
,       0.0 -- vat_total is to be calculated by the trigger function
,       0.0 -- order_total_vat_excl is to be calculated by the trigger function
,       0.0 -- order_total is to be calculated by the trigger function
,       0.0
,       'PENDING'::orderstatuses
,       'PAYMENT_PENDING'::orderstates
,       null
,       b.booking_start at time zone 'utc' - interval '1 hour' * :order_cancellation_time
,       (now() at time zone 'utc') + interval '1 hour' * :offer_validity_time
,       :order_dispute_time
,       coalesce(:order_meta::jsonb, null)
from    booking b
where   b.booking_id = :booking_id
returning *;
