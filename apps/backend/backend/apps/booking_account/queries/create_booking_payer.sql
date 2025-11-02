-- Create new user

select * from add_payer_data(
    :email
,   :phone_number
,   :first_name
,   :last_name
,   :booking_id
,   :organisation
,   :address
);
