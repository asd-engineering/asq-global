-- Fetch specific `order` record

select      o.order_id
,           o.booking_id
,           json_build_object(
                'booking_id', b.booking_id
            , 	'booking_start', b.booking_start at time zone :timezone
            , 	'booking_end', b.booking_end at time zone :timezone
            ,	'venue_name', coalesce(v.venue_name, v2.venue_name)
            ,	'space_name', coalesce(s.internal_name, '#101')
            ,   'payment_invoice_id', i.invoice_id
            ,   'attendees', b.attendees
            ) as booking
,           o.order_status
,           o.order_subtotal
,           o.service_fee
,           o.service_fee_vat
,           o.service_fee_total
,           o.vat_total
,           o.order_total_vat_excl
,           o.order_total
,           o.total_paid
,           o.refunded_total
,           o.discount_total
,           o.ts_host_approval_dl
,           o.ts_customer_approval_dl
,           o.ts_order_cancellation_dl
,           o.order_dispute_th
,           o.ts_order_dispute_dl
,           o.ts_offer_validity_dl
,           case when o.ts_payment_expiration_dl > now() at time zone 'utc' then o.payment_link
            end as payment_link
,           o.ts_payment_expiration_dl
,           o.order_state
,           o.order_meta
,			s.space_name
,			s.internal_name
,           o.payout_total
from        "order" o
join        booking b on o.booking_id = b.booking_id
join        organisation org on b.organisation_id = org.organisation_id
join        account_organisation_role aor on org.organisation_id = aor.organisation_id
join        "role" r on aor.role_id = r.role_id
join        geo g on org.coc_geo_id = g.geo_id
left join lateral (
				select 	_v.*
				from	venue _v
				where	_v.organisation_id = org.organisation_id
				and		_v.venue_id = b.venue_id
			) v on b.venue_id is not null
left join lateral (
				select 	_v.*
				from	venue _v
				where	_v.organisation_id = org.organisation_id
			) v2 on b.space_id is not null
left join   "space" s on s.venue_id = v2.venue_id
-- join vendor account
join        account as vendor on vendor.account_id = aor.account_id and r.role_type = 'OWNER'::roletype
left join   invoice i on o.order_id = i.order_id
-- join booker account
join        rel_booking_account rba on b.booking_id = rba.booking_id
            and rba.relation_type = 'booker'::bookingaccountrelationtypes
join        account as booker on rba.account_id = booker.account_id
where       :where and (s.space_id = b.space_id or v.venue_id = b.venue_id);
