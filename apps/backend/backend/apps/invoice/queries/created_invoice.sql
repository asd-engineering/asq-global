-- Inserts new `invoice` record

insert into invoice (invoice_type, order_id)
select      :invoice_type
,           :order_id
returning   invoice_year
,           invoice_month
,           invoice_number
,           invoice_id
,           invoice_type
,           order_id
,           ts_created at time zone :timezone as ts_created;
