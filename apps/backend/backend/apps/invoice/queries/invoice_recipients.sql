-- Get invoice recipients details

select		json_build_object(
				'guest_recipients', (
					select 	array_agg(
								jsonb_build_object(
									'account_id', a.account_id,
									'company_name', o.order_meta -> 'organisation_name',
									'address', o.order_meta -> 'billing_address',
									'company_coc_number', o.order_meta -> 'kvk_number',
									'company_vat_number', null,
									'email', a.email,
									'phone', a.phone,
									'locale', a.locale,
									'full_name', trim(concat(a.first_name, ' ', a.last_name)),
									'role', rba.relation_type
								)
							)
					from	account a
					join	rel_booking_account rba on rba.account_id = a.account_id
					join	booking b on b.booking_id = rba.booking_id
					join	"order" o on o.booking_id = b.booking_id
					where 	o.booking_id = :order_id
					and     b.is_afterpay_requested is false
				),
				'vendors', (
					select 	array_agg(
								jsonb_build_object(
									'account_id', a.account_id,
									'company_name', org.organisation_name,
									'address', g.address,
									'company_coc_number', org.coc,
									'company_vat_number', org.vat_number,
									'email', a.email,
									'phone', a.phone,
									'locale', a.locale,
									'full_name', trim(concat(a.first_name, ' ', a.last_name)),
									'role', r.role_type
								)
							)
					from	booking b
					join	organisation org on org.organisation_id = b.organisation_id
					join	account_organisation_role aor on aor.organisation_id = org.organisation_id
					join	"role" r on r.role_id = aor.role_id
					join	account a on aor.account_id = a.account_id
					join	geo g on g.geo_id = org.finance_geo_id
					join	"order" o on b.booking_id = o.order_id
					where 	o.order_id = :order_id
					and     r.role_type = 'OWNER'::roletype
				)
			) as recipients
from		booking b1
join		"order" o1 on b1.booking_id = o1.booking_id
where		o1.order_id = :order_id;
