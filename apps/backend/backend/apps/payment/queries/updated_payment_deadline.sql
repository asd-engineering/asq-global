-- Update 'order' record with the new payment link and expiration date
-- Update related 'order_item` records with the new payment ID

with _updated_order_items as (
    update  order_item
    set     payment_id = :payment_id
    ,       ts_updated = now()
    where   order_id = :order_id
)
update      "order"
set         payment_link = :link
,           ts_payment_expiration_dl = :ts_payment_expiration_dl
,           ts_updated = now()
where       order_id = :order_id
returning   order_id;
