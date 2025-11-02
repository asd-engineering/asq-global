import randomEmail from './randomEmail.js'
import randomPhone from './randomPhone.js'

export default {
  "first_name": "First",
  "last_name": "Last",
  "email": randomEmail(),
  "phone": { 
    "formatted_number": randomPhone(),
    "region_code":"UA",
    "phone_usage_type":"LOGIN"
  },
  "is_subscribed":false,
  "locale":"EN",
  "account_state":"BOOKER"      
};
